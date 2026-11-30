"""Summarise already-read report sources without opening stores or polling."""
from datetime import date


def _session(value):
    try:
        return value if isinstance(value, str) and date.fromisoformat(value).isoformat() == value else None
    except ValueError:
        return None


def summarize(sources, expected_session):
    checks = []
    watches = sources.get('watches') or {}
    rows = (watches.get('data') or {}).get('watches', []) if watches.get('state') == 'AVAILABLE' else []
    for watch in rows if isinstance(rows, list) else []:
        if not isinstance(watch, dict) or not (watch.get('in_top5') or watch.get('pinned')):
            continue
        instrument = watch.get('instrument')
        daily = watch.get('daily') or {}
        latest = _session(daily.get('latest_session')) if isinstance(daily, dict) else None
        expected = _session(expected_session)
        state = ('UNKNOWN' if not latest or not expected else
                 'FRESH' if latest == expected else
                 'AHEAD_OF_CUTOFF' if latest > expected else 'STALE')
        checks.append({'source': 'radar daily', 'instrument': instrument,
                       'state': state, 'observed': latest})
    capture = sources.get('capture') or {}
    if capture.get('state') == 'AVAILABLE' and isinstance(capture.get('data'), dict):
        item = capture['data']
        checks.append({'source': 'ShareData capture', 'instrument': None,
                       'state': item.get('state') or 'UNKNOWN', 'observed': item.get('finished_at')})
    monitor = sources.get('monitor') or {}
    if monitor.get('state') == 'AVAILABLE' and isinstance(monitor.get('data'), dict):
        item = monitor['data']
        if item.get('state') in ('AVAILABLE', 'PARTIAL'):
            running = item.get('worker_running')
            checks.append({'source': '5-minute monitor', 'instrument': None,
                           'state': 'RUNNING' if running is True else 'NOT_RUNNING' if running is False else 'UNKNOWN',
                           'observed': (item.get('config') or {}).get('last_check')})
    news = sources.get('news') or {}
    if news.get('state') == 'AVAILABLE' and isinstance(news.get('data'), dict):
        item = news['data']
        checks.append({'source': 'cached news', 'instrument': None,
                       'state': item.get('state') or 'UNKNOWN', 'observed': item.get('last_success')})
    if not checks:
        return {'state': 'UNAVAILABLE', 'reason': 'NO_REPORT_SOURCE_CLOCKS'}
    return {'state': 'AVAILABLE', 'data': {'state': 'PARTIAL', 'checks': checks,
            'limitation': 'Summary of report sources only; broader dashboard freshness coverage is unavailable.'}}
