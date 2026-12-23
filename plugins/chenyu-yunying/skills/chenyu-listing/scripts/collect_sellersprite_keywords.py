"""Collect real SellerSprite reverse-ASIN keywords for Listing research.

Credentials come only from the process environment. The output contains keyword
evidence, never account details or browser cookies.
"""
from __future__ import annotations

from contextlib import ExitStack, nullcontext
import argparse
import time
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

# Also support importlib-based callers without an installed Python package.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sellersprite_session import (pace_query, launch_context, ensure_login, auth_state,
                                 assert_access, private_write, SessionError, SessionStore)
from sellersprite_query_cache import QueryCache, scope, TTL

MARKET_IDS = {"US": 1, "UK": 3, "DE": 4, "FR": 5, "IT": 35691, "ES": 44551}
ASIN_RE = re.compile(r"^[A-Z0-9]{10}$")
BASE_URL = "https://www.sellersprite.com/v3/keyword-reverse/"
RECENT_PERIOD = re.compile(r"(?:最近|近)\s*30\s*天|(?:last|past)\s*30\s*days", re.I)
EMPTY_RESULTS = re.compile(r"^(?:主人\s*[-~～]\s*)?暂无相关数据(?:哦)?[!！]?$")


def parse_request(value: str) -> tuple[str, str]:
    try:
        market, asin = value.upper().split(":", 1)
    except ValueError as exc:
        raise ValueError("request must be MARKET:ASIN") from exc
    if market not in MARKET_IDS or not ASIN_RE.fullmatch(asin):
        raise ValueError(f"invalid market or ASIN in {value!r}")
    return market, asin


def parse_seasonal_month(value: str) -> tuple[tuple[str, str], str]:
    request, _, month = value.partition("=")
    try:
        key = parse_request(request)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from exc
    if not re.fullmatch(r"[0-9]{4}-(?:0[1-9]|1[0-2])", month):
        raise argparse.ArgumentTypeError("seasonal month must be MARKET:ASIN=YYYY-MM")
    return key, month


def extract_rows(page) -> list[dict]:
    rows = []
    seen = set()
    for table in page.locator("table").all():
        for row in table.locator("tbody tr").all():
            title = row.locator("td:nth-child(2) span.title[title]")
            if not title.count():
                continue
            keyword = (title.first.get_attribute("title") or "").strip()
            if not keyword or keyword.casefold() in seen:
                continue
            cells = row.locator("td")
            if cells.count() < 4:
                continue
            kinds = cells.nth(3).inner_text().strip().splitlines()
            seen.add(keyword.casefold())
            rows.append({
                "keyword": keyword,
                "traffic_types": [kind.strip() for kind in kinds if kind.strip()],
                "natural": "自然搜索词" in kinds,
            })
    return rows


def login(page, username: str, password: str) -> None:
    result = ensure_login(page, username, password, BASE_URL)
    if result.get("login_status") != "verified":
        raise SessionError(result.get("block_reason") or "sellersprite_login_unverified")
    if not page.get_by_placeholder("请输入单个ASIN或产品链接").count():
        raise RuntimeError("SellerSprite reverse-ASIN form is unavailable")


def assert_keyword_access(page) -> None:
    assert_access(page)
    if page.get_by_text("机器人检测", exact=True).first.is_visible():
        reason = "sellersprite_security_challenge_requires_user"
        page.context._chenyu_sellersprite_store.failed(reason)
        raise SessionError(reason)


def period_pattern(month: str | None) -> re.Pattern:
    if month is None:
        return RECENT_PERIOD
    year, number = month.split("-")
    return re.compile(rf"{year}(?:[-/]|\s*年\s*)0?{int(number)}\s*月?")


def select_period(page, control, period: re.Pattern) -> bool:
    if period.fullmatch(control.input_value().strip()):
        return True
    control.click()
    options = page.locator(".el-select-dropdown__item:visible")
    options.first.wait_for(state="visible", timeout=5000)
    option = options.filter(has_text=re.compile(rf"^\s*(?:{period.pattern})\s*$", period.flags)).first
    if not option.count() or "is-disabled" in (option.get_attribute("class") or "").split():
        page.keyboard.press("Escape")
        return False
    option.click()
    if not period.fullmatch(control.input_value().strip()):
        raise SessionError("sellersprite_query_period_mismatch")
    return True


def result_matches(url: str, market: str, asin: str) -> bool:
    parsed = urlsplit(url)
    params = parse_qs(parsed.query)
    return (parsed.scheme == "https" and parsed.netloc == "www.sellersprite.com"
            and parsed.path.rstrip("/") == "/v3/keyword-reverse"
            and params.get("q") == [asin] and params.get("marketId") == [str(MARKET_IDS[market])])


def collect_period(page, market: str, asin: str, month: str | None):
    assert_keyword_access(page)
    page.goto(f"{BASE_URL}?marketId={MARKET_IDS[market]}", wait_until="domcontentloaded")
    expected = {"US": "美国", "UK": "英国", "DE": "德国", "FR": "法国",
                "IT": "意大利", "ES": "西班牙"}[market]
    market_label = ""
    for _ in range(40):
        market_label = page.locator("input:visible").first.input_value()
        if expected in market_label:
            break
        page.wait_for_timeout(250)
    else:
        raise RuntimeError(f"SellerSprite market mismatch: expected {market}, got {market_label}")
    period = period_pattern(month)
    period_control = page.locator("input:visible").nth(1)
    assert_keyword_access(page)
    if not select_period(page, period_control, period):
        if month is None:
            raise SessionError("sellersprite_query_period_unavailable")
        return "unavailable", month, []
    page.get_by_placeholder("请输入单个ASIN或产品链接").first.fill(asin)
    assert_keyword_access(page)
    pace_query(page)
    page.get_by_role("button", name="立即查询", exact=True).click()
    try:
        page.wait_for_url(lambda url: result_matches(url, market, asin), timeout=30000)
    except Exception as exc:
        assert_keyword_access(page)
        raise SessionError('sellersprite_query_timeout') from exc
    try:
        page.locator("table tbody tr td:nth-child(2) span.title[title]").first.wait_for(
            state="attached", timeout=20000)
    except Exception:
        pass
    assert_keyword_access(page)
    if auth_state(page) != "authenticated":
        page.context._chenyu_sellersprite_store.failed('sellersprite_session_lost')
        raise SessionError("sellersprite_session_lost")
    if not result_matches(page.url, market, asin):
        raise SessionError("sellersprite_query_scope_mismatch")
    selected = period_control.input_value().strip()
    if not period.fullmatch(selected):
        raise SessionError("sellersprite_query_period_mismatch")
    rows = extract_rows(page)
    if rows:
        return "verified", selected, rows
    if page.get_by_text(EMPTY_RESULTS).filter(visible=True).count():
        return "empty", selected, []
    raise SessionError('sellersprite_query_no_verified_rows')


def collect(page, market: str, asin: str, *, seasonal_months=(), period_attempts=None) -> dict:
    attempts = [] if period_attempts is None else period_attempts
    for month in (None, *seasonal_months):
        status, period, rows = collect_period(page, market, asin, month)
        attempts.append({"period": period, "status": status})
        if rows:
            result = {"marketplace": market, "asin": asin, "source_tool": "sellersprite_reverse_asin",
                      "source_url": page.url, "retrieved_at": datetime.now(timezone.utc).isoformat(),
                      "period": period, "rows": rows}
            if seasonal_months:
                result["period_attempts"] = attempts
            return result
    raise SessionError("sellersprite_query_no_verified_rows")


def reusable(query, key, months):
    """A cache hit has to satisfy the browser contract, including the exact fallback chain."""
    try:
        if (not isinstance(query, dict) or (query['marketplace'], query['asin']) != key
                or query['source_tool'] != 'sellersprite_reverse_asin'
                or not result_matches(query['source_url'], *key)
                or set(parse_qs(urlsplit(query['source_url']).query)) - {'q', 'marketId', 'date', 'month'}
                or urlsplit(query['source_url']).fragment):
            return False
        stamp = datetime.fromisoformat(query['retrieved_at'])
        if stamp.tzinfo is None or not 0 <= time.time()-stamp.timestamp() < TTL:
            return False
        attempts = query.get('period_attempts', [])
        if months:
            if not isinstance(attempts, list) or not 1 <= len(attempts) <= len(months)+1:
                return False
            for i, attempt in enumerate(attempts):
                if not period_pattern(months[i-1] if i else None).fullmatch(attempt['period']):
                    return False
                if i+1 < len(attempts) and attempt['status'] not in ('empty', 'unavailable'):
                    return False
            if attempts[-1] != {'period': query['period'], 'status': 'verified'}:
                return False
        elif attempts or not RECENT_PERIOD.fullmatch(query['period']):
            return False
        rows, words = query['rows'], set()
        if not isinstance(rows, list) or not 0 < len(rows) <= 10000:
            return False
        for row in rows:
            word = row['keyword'].strip().casefold()
            kinds = row['traffic_types']
            if (not word or word in words or not isinstance(kinds, list)
                    or any(not isinstance(t, str) or not t.strip() for t in kinds)
                    or row['natural'] is not ('自然搜索词' in kinds)):
                return False
            words.add(word)
        return True
    except (KeyError, ValueError, TypeError, AttributeError, OverflowError, OSError):
        return False


def collect_requests(requests, output, open_runtime, username, password, *, seasonal_months=None,
                     verified_after=None):
    results, failures = [], []
    requests = list(dict.fromkeys(requests))
    pending = [{'marketplace': market, 'asin': asin, 'status': 'not_run'}
               for market, asin in requests]
    namespace = scope()
    store = SessionStore(username) if namespace else None
    # Limit inline waits for web batches that can be completed by the dispatcher.
    resumable = namespace and len(requests) <= 8 and output.name == 'sellersprite-keywords.json'
    budget = 0 if verified_after is not None else (120 if resumable else 1200)
    plan = [{'marketplace': m, 'asin': a, 'months': list((seasonal_months or {}).get((m,a), ()))}
            for m, a in requests]

    def checkpoint():
        data = {'queries': results, 'failures': failures, 'pending': pending}
        if namespace:
            data['query_plan'] = plan
        private_write(output, data)

    checkpoint()
    context = runtime = None
    with ExitStack() as stack:
        try:
            while pending:
                item = pending[0]
                key = (item['marketplace'], item['asin'])
                months = (seasonal_months or {}).get(key) or ()
                attempts = []
                querying = False
                cache = QueryCache(store, namespace, key, months) if namespace else None
                deadline = time.monotonic() + budget
                try:
                    lookup = (cache.lookup(budget, verified_after or 0, lambda q: reusable(q, key, months))
                              if cache else nullcontext())
                    with lookup as query:
                        hit = query is not None
                        if not hit or (verified_after is not None and not results):
                            if runtime is None:
                                runtime = stack.enter_context(open_runtime())
                            if context is None:
                                remaining = max(0, deadline - time.monotonic())
                                context, page, _ = launch_context(runtime, {'headless': True,
                                                                           'session_wait_seconds': remaining})
                                if verified_after is None:
                                    login(page, username, password)
                                else:
                                    access = ensure_login(page, username, '', BASE_URL, check_only=True)
                                    if access.get('login_status') != 'verified' or not access.get('session_reused'):
                                        raise SessionError('sellersprite_login_unverified')
                        if not hit:
                            querying = True
                            options = {"seasonal_months": months, "period_attempts": attempts} if months else {}
                            query = collect(page, *key, **options)
                        if cache:
                            store._check_operation()
                            if not hit and reusable(query, key, months):
                                cache.put(query)
                        results.append(query)
                        pending.pop(0)
                        checkpoint()
                except Exception as exc:
                    reason = str(exc) if isinstance(exc, SessionError) else (
                        'sellersprite_query_failed' if querying else 'sellersprite_collection_blocked')
                    failure = ({**item, 'status': 'failed'} if querying else {'status': 'blocked'})
                    if querying:
                        pending.pop(0)
                    if attempts:
                        failure['period_attempts'] = attempts
                    failures.append({**failure, 'reason': reason})
                    checkpoint()
                    break
                finally:
                    if cache and context is not None:
                        closing, context = context, None
                        closing.close()
        finally:
            if context is not None:
                context.close()
    return results, failures


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", action="append", required=True, help="MARKET:ASIN; repeatable")
    parser.add_argument("--seasonal-month", action="append", type=parse_seasonal_month, default=[],
                        help="MARKET:ASIN=YYYY-MM; try after an empty recent period; repeatable")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    requests = [parse_request(value) for value in args.request]
    seasonal_months = {}
    for key, month in args.seasonal_month:
        if key not in requests:
            parser.error("--seasonal-month must match a --request")
        months = seasonal_months.setdefault(key, [])
        if month not in months:
            months.append(month)
    username = os.environ.get("CHENYU_SELLERSPRITE_USERNAME", "").strip()
    password = os.environ.get("CHENYU_SELLERSPRITE_PASSWORD", "")
    if not username or not password:
        raise SystemExit("SellerSprite credentials are unavailable to this task")
    from playwright.sync_api import sync_playwright
    results, failures = collect_requests(requests, args.out, sync_playwright, username, password,
                                        seasonal_months=seasonal_months)
    print(f"Collected {len(results)} SellerSprite ASIN queries; {len(failures)} failed; output: {args.out}")
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
