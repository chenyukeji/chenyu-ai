"""Account-local evidence. Only browser-verified product data goes into this cache."""
from contextlib import closing
from datetime import date
import hashlib
import json
import os
import re
import sqlite3
import time

from sellersprite_session import SessionStore


class ProductCache:
    def __init__(self, payload, account):
        self.store = SessionStore(account)
        self.path = self.store.root / 'product-evidence.sqlite3'
        scope = os.environ.get('CHENYU_SELLERSPRITE_QUERY_SCOPE', '')
        self.enabled = bool(account and (not scope or re.fullmatch('[a-f0-9]{64}', scope)))
        self.refresh = bool(payload.get('refresh') or payload.get('refresh_sellersprite'))
        self.namespace = [scope, payload.get('url'), payload.get('table_selector'), payload.get('header_aliases')]

    def key(self, kind, market, asin, cutoff):
        return hashlib.sha256(json.dumps(
            ['products-v1', self.namespace, kind, market, asin, cutoff, str(date.today())],
            sort_keys=True, ensure_ascii=False).encode()).hexdigest()

    def get(self, kind, market, asin, cutoff=None):
        if not self.enabled or self.refresh:
            return
        self.store._check_operation()
        if self.path.is_symlink() or not self.path.is_file():
            return
        try:
            with closing(sqlite3.connect(self.path.as_uri() + '?mode=ro', uri=True, timeout=.5)) as db:
                row = db.execute('SELECT stamp,data FROM evidence WHERE key=?',
                                 (self.key(kind, market, asin, cutoff),)).fetchone()
            if row and 0 <= time.time() - row[0] < (1800 if kind == 'listing' else 86400):
                data = json.loads(row[1])
                if isinstance(data, dict) and data.get('asin') == asin and data.get('marketplace') == market:
                    return data
        except (OSError, TypeError, ValueError, sqlite3.Error):
            return

    def put(self, kind, market, asin, data, cutoff=None):
        if not self.enabled or self.path.is_symlink() or data.get('asin') != asin or data.get('marketplace') != market:
            return
        if kind == 'listing' and (not data.get('observed_at') or not data.get('product_name')
                                  or not data.get('source_ref') or not data.get('parent_asin')):
            return
        try:
            value = json.dumps(data, ensure_ascii=False)
            if len(value.encode()) > 512 * 1024:
                return
            self.path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
            if not self.path.exists():
                self.path.touch(mode=0o600)
            with closing(sqlite3.connect(self.path, timeout=2)) as db, db:
                db.execute('CREATE TABLE IF NOT EXISTS evidence(key TEXT PRIMARY KEY,stamp REAL,data TEXT)')
                db.execute('INSERT OR REPLACE INTO evidence VALUES(?,?,?)',
                           (self.key(kind, market, asin, cutoff), time.time(), value))
                db.execute('DELETE FROM evidence WHERE stamp<? OR key IN '
                           '(SELECT key FROM evidence ORDER BY stamp DESC LIMIT -1 OFFSET 2048)', (time.time()-86400,))
        except (OSError, ValueError, TypeError, sqlite3.Error):
            return
