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
