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


def read(path, timeout=8, journal_token=None):
    if not path.startswith('/') or path.startswith('//') or '\\' in path:
        raise ValueError('local path required')
    headers = {'Accept': 'application/json'}
    if journal_token:
        if path != '/api/portfolio/accounts' and not re.fullmatch(r'/api/portfolio/accounts/[a-f0-9]{24}/trades', path):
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
    if result['health']['state'] != 'AVAILABLE':
        return result
    readiness = read('/api/v1/daily-report/radar-ready')
    radar_ready = readiness.get('state') == 'AVAILABLE' and readiness.get('data', {}).get('ready') is True
    repository_safe = readiness.get('state') == 'AVAILABLE' and readiness.get('data', {}).get('repository_reads_safe') is True
    # The existing freshness GET initializes several stores; do not call it.
    result['freshness'] = {'state': 'UNAVAILABLE', 'reason': 'READ_ONLY_FRESHNESS_ENDPOINT_UNAVAILABLE'}
    for name, path in ENDPOINTS.items():
        if name != 'health':
            result[name] = ({'state': 'UNAVAILABLE', 'reason': 'RADAR_SERVICE_NOT_READY'}
                            if name in ('watches', 'swing') and not radar_ready else
                            {'state': 'UNAVAILABLE', 'reason': 'READ_ONLY_REPOSITORY_UNVERIFIED'}
                            if name in ('calendar', 'paper') and not repository_safe else read(path))
    cached_news = result.get('news') or {}
    if cached_news.get('state') == 'AVAILABLE' and not (cached_news.get('data') or {}).get('data'):
        result['news'] = {'state': 'UNAVAILABLE', 'reason': 'NEWS_CACHE_EMPTY'}
    token = journal_token or os.environ.get('JSE_REPORT_JOURNAL_TOKEN')
    result['journal'] = {'state': 'UNAVAILABLE', 'reason': 'AUTHORIZATION_NOT_CONFIGURED'}
    if token and repository_safe:
        accounts = read('/api/portfolio/accounts', journal_token=token)
        if accounts.get('state') == 'AVAILABLE' and accounts.get('data', {}).get('control_access') is True:
            entries = []
            failures = 0
            checked = 0
            for account in accounts.get('data', {}).get('accounts', []):
                key = account.get('key', '')
                if account.get('environment') == 'DEMO' and isinstance(key, str) and re.fullmatch('[a-f0-9]{24}', key):
                    checked += 1
                    response = read('/api/portfolio/accounts/' + key + '/trades', journal_token=token)
                    if response['state'] == 'AVAILABLE':
                        entries.extend(response['data'].get('trades', []))
                    else:
                        failures += 1
            result['journal'] = {'state': 'PARTIAL' if failures or not checked else 'AVAILABLE', 'data': entries,
                                 'accounts_checked': checked}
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
    return result
