import importlib.util
from pathlib import Path
from unittest.mock import MagicMock, Mock

import pytest


SCRIPT = (Path(__file__).resolve().parents[1] /
          'plugins/chenyu-yunying/skills/chenyu-listing/scripts/collect_sellersprite_keywords.py')
SPEC = importlib.util.spec_from_file_location('collect_sellersprite_keywords', SCRIPT)
COLLECTOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(COLLECTOR)


def test_market_ids_match_verified_sellersprite_selector():
    assert COLLECTOR.MARKET_IDS == {
        'US': 1, 'UK': 3, 'DE': 4, 'FR': 5, 'IT': 35691, 'ES': 44551
    }


def test_request_rejects_invalid_market_and_asin():
    assert COLLECTOR.parse_request('de:B0BJFJ3J3S') == ('DE', 'B0BJFJ3J3S')
    for value in ('US:not-an-asin', 'XX:B0BJFJ3J3S', 'B0BJFJ3J3S'):
        try:
            COLLECTOR.parse_request(value)
        except ValueError:
            pass
        else:
            raise AssertionError(f'{value} should be rejected')


def test_mid_batch_failure_preserves_success_and_not_run(tmp_path, monkeypatch):
    import json
    output = tmp_path / 'checkpoint.json'
    context, page = MagicMock(), MagicMock()
    monkeypatch.setattr(COLLECTOR, 'launch_context', lambda *a: (context, page, None))
    monkeypatch.setattr(COLLECTOR, 'login', lambda *a: None)
    seen = []
    def collect(page, market, asin):
        seen.append(market)
        if market == 'IT':
            assert len(json.loads(output.read_text())['queries']) == 1
            raise COLLECTOR.SessionError('sellersprite_account_locked')
        return {'marketplace': market, 'asin': asin, 'rows': [{'keyword': 'boucles'}]}
    monkeypatch.setattr(COLLECTOR, 'collect', collect)
    requests = [('FR', 'B000000001'), ('IT', 'B000000002'), ('ES', 'B000000003')]
    COLLECTOR.collect_requests(requests, output, MagicMock(), 'fake', 'secret')
    data = json.loads(output.read_text())
    assert seen == ['FR', 'IT']
    assert data['failures'][0]['reason'] == 'sellersprite_account_locked'
    assert data['pending'] == [{'marketplace': 'ES', 'asin': 'B000000003', 'status': 'not_run'}]
    context.close.assert_called_once()
    assert 'secret' not in output.read_text()


def test_launch_block_keeps_all_requests_pending(tmp_path, monkeypatch):
    import json
    def launch(*a):
        raise COLLECTOR.SessionError('sellersprite_account_locked')
    monkeypatch.setattr(COLLECTOR, 'launch_context', launch)
    output = tmp_path / 'blocked.json'
    COLLECTOR.collect_requests([('FR', 'B000000001')], output, MagicMock(), 'fake', 'secret')
    data = json.loads(output.read_text())
    assert data['queries'] == []
    assert len(data['pending']) == 1
    assert data['failures'][0]['reason'] == 'sellersprite_account_locked'


@pytest.mark.parametrize('recent_has_rows', [True, False])
def test_seasonal_fallback_keeps_actual_period_and_stops_after_first_result(monkeypatch, recent_has_rows):
    page = Mock(url='https://www.sellersprite.com/v3/keyword-reverse/?q=B012345678&marketId=1')
    rows = [{'keyword': 'eid mubarak decor'}]
    recent = ('verified', '最近30天', rows) if recent_has_rows else ('empty', '最近30天', [])
    collect_period = Mock(side_effect=[recent, ('verified', '2026-03', rows)])
    monkeypatch.setattr(COLLECTOR, 'collect_period', collect_period)

    result = COLLECTOR.collect(page, 'US', 'B012345678', seasonal_months=['2026-03', '2026-02'])

    assert [call.args[-1] for call in collect_period.call_args_list] == (
        [None] if recent_has_rows else [None, '2026-03'])
    assert result['period'] == ('最近30天' if recent_has_rows else '2026-03')
    assert result['rows'] == rows
    assert result['period_attempts'][-1] == {'period': result['period'], 'status': 'verified'}


def test_seasonal_fallback_stops_on_verification_and_records_checked_periods(tmp_path, monkeypatch):
    import json

    context, page = MagicMock(), MagicMock()
    monkeypatch.setattr(COLLECTOR, 'launch_context', lambda *args: (context, page, None))
    monkeypatch.setattr(COLLECTOR, 'login', lambda *args: None)
    collect_period = Mock(side_effect=[
        ('empty', '最近30天', []), ('unavailable', '2026-03', []),
        COLLECTOR.SessionError('sellersprite_security_challenge_requires_user'),
    ])
    monkeypatch.setattr(COLLECTOR, 'collect_period', collect_period)
    request = ('US', 'B012345678')
    output = tmp_path / 'seasonal.json'
    COLLECTOR.collect_requests([request], output, MagicMock(), 'fake', 'secret',
                               seasonal_months={request: ['2026-03', '2026-02', '2026-01']})

    data = json.loads(output.read_text())
    assert [call.args[-1] for call in collect_period.call_args_list] == [None, '2026-03', '2026-02']
    assert data['queries'] == []
    assert data['failures'][0]['reason'] == 'sellersprite_security_challenge_requires_user'
    assert data['failures'][0]['period_attempts'] == [
        {'period': '最近30天', 'status': 'empty'}, {'period': '2026-03', 'status': 'unavailable'},
    ]
    context.close.assert_called_once()


def test_period_and_scope_are_verified_on_empty_result(monkeypatch):
    page = MagicMock(url='https://www.sellersprite.com/v3/keyword-reverse/?q=B012345678&marketId=1')
    controls = page.locator.return_value
    controls.first.input_value.return_value = '美国站'
    controls.nth.return_value.input_value.return_value = '最近30天'
    monkeypatch.setattr(COLLECTOR, 'assert_keyword_access', Mock())
    monkeypatch.setattr(COLLECTOR, 'auth_state', lambda page: 'authenticated')
    monkeypatch.setattr(COLLECTOR, 'extract_rows', lambda page: [])
    marker = page.get_by_text.return_value.filter.return_value.count
    marker.return_value = 1
    assert COLLECTOR.collect_period(page, 'US', 'B012345678', None) == ('empty', '最近30天', [])
    marker.return_value = 0
    with pytest.raises(COLLECTOR.SessionError, match='no_verified_rows'):
        COLLECTOR.collect_period(page, 'US', 'B012345678', None)
    controls.nth.return_value.input_value.side_effect = ['2026-03', '最近30天']
    with pytest.raises(COLLECTOR.SessionError, match='period_mismatch'):
        COLLECTOR.collect_period(page, 'US', 'B012345678', '2026-03')
    controls.nth.return_value.input_value.side_effect = None
    page.url += '&marketId=4'
    with pytest.raises(COLLECTOR.SessionError, match='scope_mismatch'):
        COLLECTOR.collect_period(page, 'US', 'B012345678', None)


@pytest.fixture
def website(tmp_path, monkeypatch):
    import json
    import time
    from datetime import datetime, timezone
    entry = tmp_path/'entry.json'
    entry.write_text(json.dumps({'version': 1, 'browser_data_dir': str(tmp_path)}))
    monkeypatch.setenv('CHENYU_SELLERSPRITE_ENTRY_CONFIG', str(entry))
    monkeypatch.setenv('CHENYU_SELLERSPRITE_QUERY_SCOPE', 'a'*64)
    monkeypatch.setattr(COLLECTOR, 'launch_context', lambda *args: (MagicMock(), MagicMock(), None))
    monkeypatch.setattr(COLLECTOR, 'login', lambda *args: None)

    def collect(page, market, asin, **options):
        time.sleep(.03)
        result = dict(asin=asin, marketplace=market, retrieved_at=datetime.now(timezone.utc).isoformat(),
                      source_url=COLLECTOR.BASE_URL+f'?marketId={COLLECTOR.MARKET_IDS[market]}&q={asin}',
                      source_tool='sellersprite_reverse_asin', period='最近30天',
                      rows=[dict(keyword='cake', natural=True, traffic_types=['自然搜索词'])])
        if options:
            result['period_attempts'] = [dict(period='最近30天', status='verified')]
        return result
    live = Mock(side_effect=collect)
    monkeypatch.setattr(COLLECTOR, 'collect', live)

    def submit(n, market='DE', months=(), **opts):
        key = market, 'B012345678'
        return COLLECTOR.collect_requests([key, key], tmp_path/f'{n}.json', MagicMock(), f'user{n}', 'secret',
                                          seasonal_months={key: months}, **opts)
    return submit, live


def test_simultaneous_submissions_single_flight_and_exact_scope(website, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    submit, live = website
    with ThreadPoolExecutor(6) as pool:
        results = list(pool.map(submit, range(6)))
    assert live.call_count == 1
    assert all(v == results[0] for v in results) and len(results[0][0]) == 1
    assert results[0][1] == []
    submit(6, 'US')
    submit(7, months=['2025-02'])
    submit(8, months=['2025-02'])
    assert live.call_count == 3
    monkeypatch.setenv('CHENYU_SELLERSPRITE_QUERY_SCOPE', 'b'*64)
    submit(9)
    assert live.call_count == 4
    monkeypatch.delenv('CHENYU_SELLERSPRITE_QUERY_SCOPE')
    submit(10)
    submit(11)
    assert live.call_count == 6


def test_no_empty_reuse_and_no_guard_bypass(website, monkeypatch):
    import time
    submit, live = website
    original = live.side_effect
    live.side_effect = COLLECTOR.SessionError('sellersprite_query_no_verified_rows')
    assert submit(1)[1][0]['reason'] == 'sellersprite_query_no_verified_rows'
    live.side_effect = original
    assert submit(2)[0]
    COLLECTOR.SessionStore('user3').failed('sellersprite_security_challenge_requires_user')
    assert submit(3)[1][0]['reason'] == 'sellersprite_security_challenge_requires_user'
    assert live.call_count == 2
    monkeypatch.setattr(COLLECTOR, 'ensure_login', lambda *a, **kw: dict(login_status='verified',session_reused=True))
    assert submit(4, verified_after=time.time())[0]
    assert live.call_count == 3


def test_reject_corruption_wrong_scope_and_stale_results(website):
    submit, _ = website
    q = submit(5)[0][0]
    valid = lambda item: COLLECTOR.reusable(item, ('DE','B012345678'), ())
    assert valid(q)
    for fields in [dict(rows=[]), dict(rows=q['rows']*2), dict(source_url=q['source_url']+'&token=x'),
                   dict(period='2025-12'), dict(retrieved_at='2020-01-01T00:00:00+00:00'),
                   dict(marketplace='US'), dict(asin='B012345679'), dict(rows=[{}])]:
        assert not valid({**q, **fields})


def test_shared_budget_and_recovery_uses_live_assigned_session(website, monkeypatch, tmp_path):
    import json
    import time
    submit, live = website
    launch = Mock(return_value=(MagicMock(), MagicMock(), None))
    monkeypatch.setattr(COLLECTOR, 'launch_context', launch)
    login = Mock(return_value=dict(login_status='verified',session_reused=True))
    monkeypatch.setattr(COLLECTOR, 'ensure_login', login)
    after = time.time()
    output = tmp_path/'sellersprite-keywords.json'
    COLLECTOR.collect_requests([('DE','B012345678')],output,MagicMock(),'user1','secret')
    assert 0 < launch.call_args.args[1]['session_wait_seconds'] <= 120
    assert json.loads(output.read_text())['query_plan'] == [dict(marketplace='DE',asin='B012345678',months=[])]
    assert submit(1,verified_after=after)[0]
    assert login.call_args.kwargs['check_only'] and login.call_args.args[2] == ''
    assert live.call_count == 1
    assert submit(2,verified_after=after)[0]
    assert live.call_count == 2


def test_historical_chain_is_bound_to_exact_order(website):
    submit, _ = website
    q = submit(1, months=['2025-03','2025-04'])[0][0]
    q['period']='2025-04'
    q['period_attempts']=[dict(period='最近30天',status='empty'),dict(period='2025-03',status='unavailable'),
                          dict(period='2025-04',status='verified')]
    assert COLLECTOR.reusable(q, ('DE','B012345678'), ['2025-03','2025-04'])
    assert not COLLECTOR.reusable(q, ('DE','B012345678'), ['2025-04','2025-03'])
    assert not COLLECTOR.reusable(q, ('DE','B012345678'), [])


def test_warm_query_does_not_wait_for_a_lock_or_launch(website, monkeypatch):
    submit, live = website
    result = submit(1)
    monkeypatch.setattr(COLLECTOR.QueryCache, 'turn', Mock(side_effect=AssertionError('waited')))
    monkeypatch.setattr(COLLECTOR, 'launch_context', Mock(side_effect=AssertionError('opened')))
    assert submit(2) == result
    assert live.call_count == 1
