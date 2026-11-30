"""Bounded loopback GETs for reporting; never contact a provider directly."""
import json
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, HTTPRedirectHandler, ProxyHandler, build_opener

BASE = 'http://127.0.0.1:5000'
ENDPOINTS = {
    'health': '/health',
    'watches': '/api/v1/strategy-radar/watches',
    'swing': '/api/v1/strategy-radar/swing',
    'monitor': '/api/v1/strategy-radar/monitor',
    'freshness': '/api/v1/data-freshness',
    'news': '/api/feed/news',
    'calendar': '/api/market-intelligence/research-calendar',
}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def read(path, timeout=8):
    if not path.startswith('/') or path.startswith('//') or '\\' in path:
        raise ValueError('local path required')
    request = Request(BASE + path, headers={'Accept': 'application/json'})
    try:
        with build_opener(ProxyHandler({}), NoRedirect()).open(request, timeout=timeout) as response:
            body = response.read(16_000_001)
        if len(body) > 16_000_000:
            return {'state': 'UNAVAILABLE', 'reason': 'RESPONSE_TOO_LARGE'}
        payload = json.loads(body)
        return {'state': 'AVAILABLE', 'data': payload} if isinstance(payload, dict) else {'state': 'UNAVAILABLE', 'reason': 'INVALID_RESPONSE'}
    except (HTTPError, URLError, TimeoutError, OSError, ValueError, UnicodeError):
        return {'state': 'UNAVAILABLE', 'reason': 'LOCAL_ENDPOINT_UNAVAILABLE'}


def collect(session=None):
    result = {'health': read(ENDPOINTS['health'], timeout=5)}
    if result['health']['state'] != 'AVAILABLE':
        return result
    for name, path in ENDPOINTS.items():
        if name != 'health':
            result[name] = read(path)
    watches = result.get('watches', {}).get('data', {}).get('watches', [])
    chosen = set()
    from .report import _local_date
    for event in result.get('monitor', {}).get('data', {}).get('events', []):
        if session is not None and _local_date(event.get('observed_at')) == session:
            chosen.add(event.get('instrument'))
    result['intraday'] = {}
    result['quotes'] = {}
    result['evidence'] = {}
    for instrument in sorted(x for x in chosen if isinstance(x, str)):
        if isinstance(instrument, str) and instrument.isalnum() and len(instrument) <= 16:
            result['intraday'][instrument] = read('/api/v1/strategy-radar/intraday/' + quote(instrument, safe=''))
    for watch in watches:
        instrument = watch.get('instrument')
        if (watch.get('in_top5') or watch.get('pinned')) and isinstance(instrument, str) and instrument.isalnum() and len(instrument) <= 16:
            encoded = quote(instrument, safe='')
            result['quotes'][instrument] = read('/api/v1/strategy-radar/quotes/' + encoded + '?view=swing')
            result['evidence'][instrument] = read('/api/v1/strategy-radar/evidence/' + encoded + '?profile=jse_swing_3_5d&view=summary')
    return result
