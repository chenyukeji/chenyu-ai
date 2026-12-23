from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'plugins/chenyu-kaifa/skills/chenyu-xuanpin/scripts'))
from sellersprite_product_evidence import parse_monthly_table, collect_product_evidence


def table(values):
    return {'headers': ['', '2026-01', '2026-02', '2026-03', '2026-10', ''],
            'rows': [['', '$500', '$600', '$700', '$800'], ['', *values]],
            'labels': ['月销售额', '月销量']}


def parse(value, **kwargs):
    return parse_monthly_table(value, marketplace='US', asin='B07XW1MJD8',
        source_ref='https://www.sellersprite.com/v3/competitor-lookup', as_of_date='2026-10-13', **kwargs)


def test_parent_months_match_sales_row_and_exclude_current_month():
    points, missing = parse(table(['58', '75', '0', '403']))
    assert [(p['month'], p['estimated_sales']) for p in points] == [('2026-01', 58), ('2026-02', 75), ('2026-03', 0)]
    assert all(p['sales_scope'] == 'parent' and p['period_complete'] for p in points)
    assert missing == []


def test_child_thresholds_remain_lower_bounds_not_exact_sales():
    points, missing = parse(table(['100,000+', '80K+', 'N/A', '100,000+']), sales_scope='child')
    assert [p['estimated_sales'] for p in points] == [100000, 80000]
    assert [p['sales_display'] for p in points] == ['100,000+', '80K+']
    assert all(p['value_kind'] == 'lower_bound' and p['sales_scope'] == 'child' for p in points)
    assert missing == ['2026-03']


def test_missing_cells_do_not_become_zero_and_duplicate_months_fail():
    points, missing = parse(table(['-', '', '25', '50']))
    assert len(points) == 1 and points[0]['estimated_sales'] == 25
    assert missing == ['2026-01', '2026-02']
    value = table(['10', '20', '30', '40']); value['headers'][2] = '2026-01'
    with pytest.raises(ValueError, match='duplicate_history_month'):
        parse(value)


def test_revenue_only_table_cannot_be_mislabeled_as_sales():
    value = table(['1', '2', '3', '4']); value['labels'] = ['月销售额', '平均单价']
    with pytest.raises(ValueError, match='monthly_sales_row_unverified'):
        parse(value)


@pytest.mark.parametrize('payload', [
    {'marketplace': 'US', 'asins': []},
    {'marketplace': 'US', 'asins': ['../bad']},
    {'marketplace': 'FR', 'asins': ['B07XW1MJD8']},
    {'marketplace': 'US', 'asins': ['B07XW1MJD8'], 'sales_scope': 'sum'},
])
def test_invalid_request_fails_before_launching_browser(payload):
    with pytest.raises(ValueError):
        collect_product_evidence(payload)


def test_less_than_sales_preserve_month_as_upper_bound():
    points, missing = parse(table(['<\u00a05', '＜5', 'N/A', '40']))
    assert missing == ['2026-03']
    assert len(points) == 2
    assert all(p['value_kind'] == 'upper_bound' and p['bound_exclusive'] for p in points)
    assert all(p['estimated_sales'] == 5 for p in points)


def test_short_or_gapped_history_is_not_complete():
    from product_evidence import history_is_sufficient
    points, _ = parse(table(['13', '202', 'N/A', '40']))
    assert not history_is_sufficient(points)
    full = [{**points[0], 'month': f'2025-{m:02}'} for m in range(1, 13)]
    assert history_is_sufficient(full)
    assert not history_is_sufficient(full[:6] + full[7:])
    full[-1]['sales_scope'] = 'child'
    assert not history_is_sufficient(full)


@pytest.fixture
def isolated(tmp_path, monkeypatch):
    import sellersprite_product_evidence as evidence
    import sellersprite_session as session
    monkeypatch.setattr(session, 'base_dir', lambda: tmp_path)
    monkeypatch.setenv('CHENYU_SELLERSPRITE_USERNAME', 'test-account')
    monkeypatch.setenv('CHENYU_SELLERSPRITE_PASSWORD', 'fake')
    monkeypatch.setenv('CHENYU_SELLERSPRITE_QUERY_SCOPE','a'*64)
    return evidence


def test_product_cache_isolates_market_account_tenant_and_expiry(isolated, monkeypatch):
    import sellersprite_product_cache as module
    payload = {'url': isolated.LOOKUP_URL}
    cache = module.ProductCache(payload, 'test-account')
    t = [1000]
    monkeypatch.setattr(module.time, 'time', lambda: t[0])
    key = ('listing','US','B07XW1MJD8')
    row = dict(asin=key[2], marketplace='US', observed_at='2026-12-23', product_name='Product',
               source_ref=isolated.LOOKUP_URL, parent_asin='B123456789')
    cache.put(*key, dict(row, product_name=''))
    assert not cache.get(*key)
    cache.put(*key, row)
    assert cache.get(*key) == row
    assert not cache.get('listing', 'DE', key[2])
    assert not module.ProductCache(payload, 'other').get(*key)
    result = isolated.browser.collect_sellersprite_by_asin(dict(marketplace='US',asins=[key[2]]*2))
    assert result['records'] == [row] and result['outcomes'][0]['query_mode']=='cache'
    monkeypatch.setenv('CHENYU_SELLERSPRITE_QUERY_SCOPE','b'*64)
    assert not module.ProductCache(payload, 'test-account').get(*key)
    t[0] += 1801
    assert not cache.get(*key)


def test_resume_only_missing_scope_and_no_browser_after_success(isolated, monkeypatch, tmp_path):
    from unittest.mock import MagicMock
    e = isolated
    asin, parent = 'B07XW1MJD8','B123456789'
    page = MagicMock()
    page.locator.return_value.filter.return_value.first.inner_text.return_value = '父ASIN : '+parent
    launch = MagicMock(return_value=(MagicMock(),page,None))
    monkeypatch.setattr(e.browser,'_require_playwright',lambda: MagicMock())
    monkeypatch.setattr(e,'launch_context',launch)
    monkeypatch.setattr(e,'assert_access',lambda p: None)
    monkeypatch.setattr(e,'ensure_login',lambda *a,**kw:{'login_status':'verified'})
    monkeypatch.setattr(e.browser,'_select_sellersprite_market',MagicMock())
    monkeypatch.setattr(e.browser,'_wait_sellersprite_query',lambda *a: ([dict(asin=asin,marketplace='US')],0,'matched'))
    calls=[]
    def read(page,row,market,asin,target,scope,*args):
        calls.append(scope)
        if calls==['parent','child']:
            raise TimeoutError()
        return {'collection_status':'partial','history':[{'asin':target,'sales_scope':scope}]}
    monkeypatch.setattr(e,'read_series',read)
    args=dict(marketplace='US',asins=[asin,asin],run_dir=str(tmp_path),as_of_date='2026-12-23')
    assert e.collect_product_evidence(args)['pending']=={asin:['child']}
    assert not e.collect_product_evidence(args)['pending']
    assert calls == ['parent','child','child']
    result=e.collect_product_evidence(dict(args,sales_scope='child'))
    assert set(result['products'][0]['series'])=={'child'}
    assert launch.call_count==2
    assert e.collect_product_evidence(dict(args,as_of_date='2026-11-23'))['status']=='PARTIAL'
    assert calls[-2:]==['parent','child'] and launch.call_count==3


def test_history_timeouts_stop_and_keep_unattempted_products(isolated, monkeypatch):
    from unittest.mock import MagicMock
    e = isolated
    monkeypatch.setattr(e.browser, '_require_playwright', lambda: MagicMock())
    context = MagicMock()
    monkeypatch.setattr(e, 'launch_context', lambda *args: (context, MagicMock(), None))
    monkeypatch.setattr(e, 'ensure_login', lambda *a, **kw: {'login_status': 'verified'})
    monkeypatch.setattr(e, 'assert_access', lambda page: None)
    def timed_out(page, market, asin, options):
        return dict(asin=asin, collection_status='partial',
                    series={'parent': {'block_reason':'TimeoutError','history':[]}})
    monkeypatch.setattr(e, 'read_history', timed_out)
    asins = ['B123456780','B123456781','B123456782']
    output = e.collect_product_evidence(dict(marketplace='US', asins=asins))
    assert output['block_reason']=='history_timeout_pause'
    assert list(output['pending'])==asins
    assert [x['asin'] for x in output['products']]==asins[:2]
    context.close.assert_called_once()


def test_paused_account_never_queries_or_reuses_old_results(isolated, monkeypatch):
    import sellersprite_session as session
    session.SessionStore().failed('sellersprite_security_challenge_requires_user')
    monkeypatch.setattr(isolated.browser, '_require_playwright', lambda: pytest.fail('unexpected browser'))
    result = isolated.collect_product_evidence(dict(marketplace='US', asins=['B123456780']))
    assert result['block_reason']=='sellersprite_security_challenge_requires_user'
    assert result['pending']=={'B123456780':['parent','child']}
