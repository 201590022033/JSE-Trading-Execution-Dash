"""Bounded loopback GETs for reporting; never contact a provider directly."""
import json
import os
import re
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, HTTPRedirectHandler, ProxyHandler, build_opener

BASE = 'http://127.0.0.1:5000'
ENDPOINTS = {
    'health': '/api/v1/daily-report/health',
    'watches': '/api/v1/strategy-radar/watches',
    'swing': '/api/v1/strategy-radar/swing',
    'monitor': '/api/v1/daily-report/monitor',
    'news': '/api/v1/daily-report/news',
    'calendar': '/api/market-intelligence/research-calendar',
    'share_catalog': '/api/public-shares',
    'capture': '/api/v1/daily-report/capture',
    'paper': '/api/paper/status',
}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


SLOW_LOCAL_READS = frozenset({ENDPOINTS['capture'], ENDPOINTS['swing']})


def read(path, timeout=None, journal_token=None):
    if not path.startswith('/') or path.startswith('//') or '\\' in path:
        raise ValueError('local path required')
    # These endpoints may rebuild retained local data on a cold dashboard.
    # Keep an upper bound, but do not mistake a successful 10-second read for
    # unavailable data just because ordinary lightweight GETs allow 8 seconds.
    if timeout is None:
        timeout = 30 if path in SLOW_LOCAL_READS else 8
    headers = {'Accept': 'application/json'}
    if journal_token:
        if path != '/api/v1/daily-report/journal':
            raise ValueError('journal token is restricted to local journal reads')
        headers['Authorization'] = 'Bearer ' + journal_token
    request = Request(BASE + path, headers=headers)
    try:
        with build_opener(ProxyHandler({}), NoRedirect()).open(request, timeout=timeout) as response:
            body = response.read(16_000_001)
        if len(body) > 16_000_000:
            return {'state': 'UNAVAILABLE', 'reason': 'RESPONSE_TOO_LARGE'}
        payload = json.loads(body)
        return {'state': 'AVAILABLE', 'data': payload} if isinstance(payload, dict) else {'state': 'UNAVAILABLE', 'reason': 'INVALID_RESPONSE'}
    except (HTTPError, URLError, TimeoutError, OSError, ValueError, UnicodeError):
        return {'state': 'UNAVAILABLE', 'reason': 'LOCAL_ENDPOINT_UNAVAILABLE'}


def collect(session=None, journal_token=None):
    result = {'health': read(ENDPOINTS['health'], timeout=5)}
    # Project A has not yet exposed an authenticated, read-only ViewPoint
    # portfolio handoff. Keep the email hook explicit and empty until it does;
    # never infer balances or holdings from journal or paper records.
    result['portfolio_status'] = {
        'state': 'UNAVAILABLE',
        'reason': 'PROJECT_A_PORTFOLIO_SOURCE_NOT_WIRED',
    }
    if result['health']['state'] != 'AVAILABLE':
        return result
    readiness = read('/api/v1/daily-report/radar-ready')
    radar_ready = readiness.get('state') == 'AVAILABLE' and readiness.get('data', {}).get('ready') is True
    repository_safe = readiness.get('state') == 'AVAILABLE' and readiness.get('data', {}).get('repository_reads_safe') is True
    # The existing freshness GET initializes several stores; do not call it.
    for name, path in ENDPOINTS.items():
        if name != 'health':
            result[name] = ({'state': 'UNAVAILABLE', 'reason': 'RADAR_SERVICE_NOT_READY'}
                            if name in ('watches', 'swing') and not radar_ready else
                            {'state': 'UNAVAILABLE', 'reason': 'READ_ONLY_REPOSITORY_UNVERIFIED'}
                            if name in ('calendar', 'paper') and not repository_safe else read(path))
    result['source_policies'] = (read('/api/v1/daily-report/source-policies') if repository_safe
                                 else {'state': 'UNAVAILABLE', 'reason': 'READ_ONLY_REPOSITORY_UNVERIFIED'})
    cached_news = result.get('news') or {}
    if cached_news.get('state') == 'AVAILABLE' and not (cached_news.get('data') or {}).get('data'):
        result['news'] = {'state': 'UNAVAILABLE', 'reason': 'NEWS_CACHE_EMPTY'}
    token = journal_token or os.environ.get('JSE_REPORT_JOURNAL_TOKEN')
    result['journal'] = {'state': 'UNAVAILABLE', 'reason': 'AUTHORIZATION_NOT_CONFIGURED'}
    if token and repository_safe:
        response = read('/api/v1/daily-report/journal', journal_token=token)
        data = response.get('data') or {}
        if response.get('state') == 'AVAILABLE' and data.get('state') in ('AVAILABLE', 'PARTIAL'):
            result['journal'] = {'state': data['state'], 'data': data.get('trades', [])}
    watches = result.get('watches', {}).get('data', {}).get('watches', [])
    chosen = set()
    from .report import _local_date
    for event in result.get('monitor', {}).get('data', {}).get('events', []):
        if session is not None and _local_date(event.get('observed_at')) == session:
            chosen.add(event.get('instrument'))
    result['intraday'] = {}
    result['quotes'] = {}
    result['evidence'] = {}
    result['issuer_news'] = {}
    result['proposals'] = {}
    for instrument in sorted(x for x in chosen if isinstance(x, str)):
        if isinstance(instrument, str) and instrument.isalnum() and len(instrument) <= 16:
            result['intraday'][instrument] = read('/api/v1/daily-report/intraday/' + quote(instrument, safe=''))
    for watch in watches:
        instrument = watch.get('instrument')
        if (watch.get('in_top5') or watch.get('pinned')) and isinstance(instrument, str) and instrument.isalnum() and len(instrument) <= 16:
            encoded = quote(instrument, safe='')
            result['quotes'][instrument] = read('/api/v1/daily-report/quotes/' + encoded)
            result['evidence'][instrument] = read('/api/v1/strategy-radar/evidence/' + encoded + '?profile=jse_swing_3_5d&view=summary')
            result['issuer_news'][instrument] = (read('/api/market-intelligence/issuer-news/' + encoded + '?product=CASH_SHARE')
                                                  if repository_safe else {'state': 'UNAVAILABLE', 'reason': 'READ_ONLY_REPOSITORY_UNVERIFIED'})
            evaluation = result.get('swing', {}).get('data', {}).get('evaluations', {}).get(instrument, {})
            if watch.get('pinned') or watch.get('state') in ('DEVELOPING', 'ENTRY_MET') or evaluation.get('entry_conditions_met') is True:
                result['proposals'][instrument] = read('/api/v1/strategy-radar/research-proposal/' + encoded + '?product=CASH_SHARE')
    from .freshness_snapshot import summarize
    result['freshness'] = summarize(result, session)
    return result
