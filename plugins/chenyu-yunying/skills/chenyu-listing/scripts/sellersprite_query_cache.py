"""Host-local reverse-ASIN evidence. Never persist a task, credential, or browser state."""
from contextlib import contextmanager, closing
from datetime import datetime
import hashlib
import json
import os
import re
import sqlite3
import time

from sellersprite_session import SessionStore

TTL = 1800
MAX_BYTES = 512 * 1024


def scope():
    value = os.environ.get('CHENYU_SELLERSPRITE_QUERY_SCOPE', '')
    return value if re.fullmatch('[a-f0-9]{64}', value) else None


class QueryCache:
    def __init__(self, store, namespace, key, months):
        self.store = store
        self.root = store.root.parent.parent / 'listing-queries' / namespace
        self.digest = hashlib.sha256(json.dumps(['reverse-v1', *key, *months]).encode()).hexdigest()

    @contextmanager
    def lookup(self, timeout, after, valid):
        # Concurrent readers do not queue behind a writer or each other.
        # Misses must re-read under the lease after an earlier collector finishes.
        self.store._check_operation()
        value = self.get(after)
        if valid(value):
            yield value
            return
        with self.turn(timeout):
            value = self.get(after)
            yield value if valid(value) else None

    @contextmanager
    def turn(self, timeout):
        # One bounded lock stripe per query. Never wait for another key while
        # holding an account, including when two batches list ASINs in reverse.
        lease = SessionStore(self.store.account)
        lease.root = self.root
        lease.acquire(timeout, name=self.digest[:2]+'.lock', check=self.store._check_operation)
        try:
            self.store._check_operation()
            yield
        finally:
            lease.release()

    def _db(self, *, readonly=False):
        path = self.root / 'keywords.sqlite3'
        if path.is_symlink():
            raise OSError('Invalid evidence cache')
        if readonly:
            return sqlite3.connect(path.as_uri()+'?mode=ro', uri=True, timeout=.1)
        if not path.exists():
            path.touch(mode=0o600, exist_ok=True)
        return sqlite3.connect(path, timeout=2)

    def get(self, after=0):
        try:
            with closing(self._db(readonly=True)) as db:
                row = db.execute('SELECT data, stamp, origin FROM evidence WHERE id=?', (self.digest,)).fetchone()
            if not row or not 0 <= time.time()-row[1] < TTL or row[1] <= after:
                return
            # Fresh proof for a stopped task must originate on its assigned account.
            if after and row[2] != self.store.root.name:
                return
            result = json.loads(row[0])
            if datetime.fromisoformat(result['retrieved_at']).timestamp() == row[1]:
                return result
        except (OSError, sqlite3.Error, ValueError, TypeError, KeyError, OverflowError):
            return

    def put(self, query):
        data = json.dumps(query, ensure_ascii=False)
        if len(data.encode()) > MAX_BYTES:
            return
        stamp = datetime.fromisoformat(query['retrieved_at']).timestamp()
        try:
            with closing(self._db()) as db, db:
                db.execute('CREATE TABLE IF NOT EXISTS evidence(id TEXT PRIMARY KEY, stamp REAL, data TEXT, origin TEXT)')
                db.execute('INSERT OR REPLACE INTO evidence VALUES(?,?,?,?)',
                           (self.digest, stamp, data, self.store.root.name))
                db.execute('DELETE FROM evidence WHERE stamp<? OR id IN '
                           '(SELECT id FROM evidence ORDER BY stamp DESC LIMIT -1 OFFSET 512)', (time.time()-TTL,))
        except (OSError, sqlite3.Error):
            # A cache write failure must not invalidate a real browser result.
            return
