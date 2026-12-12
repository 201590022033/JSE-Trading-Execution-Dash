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


def read_portfolio_status():
    """Read the retained snapshot only; this path never starts a broker browser."""
    from application.portfolio_snapshot import OST_SOURCE, OST_SNAPSHOT_PATH, PortfolioSnapshotStore

    snapshot = PortfolioSnapshotStore(
        OST_SNAPSHOT_PATH, source=OST_SOURCE,
    ).report_status()
    if not snapshot.get("last_successful_at"):
        return {"state": "UNAVAILABLE",
                "reason": snapshot.get("reason") or "PORTFOLIO_SNAPSHOT_UNAVAILABLE"}
    account_section = snapshot.get("accounts", {})
    account_rows = account_section.get("rows", [])
    account = account_rows[0] if account_rows else {}
    if not account.get("account_id"):
        return {"state": "UNAVAILABLE", "reason": "ACCOUNT_IDENTITY_UNAVAILABLE"}
    positions_section = snapshot.get("positions", {})
    orders_section = snapshot.get("working_orders", {})
    positions = []
    for row in positions_section.get("rows", []):
        positions.append({
            "ticker": row.get("instrument_id") or row.get("instrument_name"),
            "instrument_name": row.get("instrument_name"),
            "instrument_type": row.get("instrument_type"),
            "direction": row.get("direction"),
            "qty": row.get("quantity"),
            "entry": row.get("entry_price"),
            "last": row.get("current_price"),
            "market_value": row.get("market_value"),
            "notional_exposure": row.get("notional_exposure"),
            "unrealised_pnl": row.get("unrealised_pnl"),
            "realised_pnl": row.get("realised_pnl"),
            "margin_allocated": row.get("margin_allocated"),
            "pending_qty": row.get("pending_quantity"),
            "unit_cost": row.get("unit_cost"),
            "total_cost": row.get("total_cost"),
            "previous_close_or_mtm": row.get("previous_close_or_mtm"),
            "current_or_bid_price": row.get("current_or_bid_price"),
            "current_value": row.get("current_value"),
            "daily_price_change": row.get("daily_price_change"),
            "daily_change_percent": row.get("daily_change_percent"),
            "daily_pnl": row.get("daily_pnl"),
            "total_price_change": row.get("total_price_change"),
            "total_change_percent": row.get("total_change_percent"),
            "total_pnl": row.get("total_pnl"),
            "initial_margin": row.get("initial_margin"),
            "portfolio_weight_percent": row.get("portfolio_weight_percent"),
            "expiry_label": row.get("expiry_label"),
            "current_price_basis": row.get("current_price_basis"),
            "currency": row.get("currency"),
            "price_unit": row.get("price_unit"),
            "contract_id": row.get("contract_id"),
            "contract_expiry": row.get("contract_expiry"),
            "opened_at": row.get("opened_at"),
            "status": row.get("status"),
        })
    data = {
        "broker_data": True,
        "source_label": snapshot.get("source"),
        "connection_state": snapshot.get("connection_state"),
        "freshness": snapshot.get("accounts", {}).get("freshness") or snapshot.get("freshness"),
        "retrieved_at": (snapshot.get("accounts", {}).get("last_successful_at")
                         or account.get("retrieved_at")
                         or snapshot.get("last_successful_at")),
        "valuation_at": account.get("valuation_at"),
        "account_currency": account.get("currency"),
        "verified": True,
        "account_value": account.get("total_portfolio_value"),
        "account_balance": account.get("account_balance"),
        "account_equity": account.get("account_equity"),
        "cash": account.get("cash_balance"),
        "cash_balance": account.get("cash_balance"),
        "available_funds": account.get("available_funds"),
        "buying_power": account.get("buying_power"),
        "margin_used": account.get("margin_used"),
        "available_margin": account.get("available_margin"),
        "initial_margin_requirement": account.get("initial_margin_requirement"),
        "jset_cash_balance": account.get("jset_cash_balance"),
        "derivatives_initial_margin": account.get("derivatives_initial_margin"),
        "daily_derivatives_pnl": account.get("daily_derivatives_pnl"),
        "total_cash": account.get("total_cash"),
        "available_trading_funds": account.get("available_trading_funds"),
        "available_before_auto_close_out": account.get("available_before_auto_close_out"),
        "unrealised_pnl": account.get("unrealised_pnl"),
        "realised_pnl": account.get("realised_pnl"),
        "day_pnl": account.get("daily_pnl"),
        "total_pnl": account.get("total_pnl"),
        "account_state": account_section.get("state", "UNAVAILABLE"),
        "positions_state": positions_section.get("state", "UNAVAILABLE"),
        "positions_freshness": positions_section.get("freshness"),
        "open_positions": positions,
        "working_orders_state": orders_section.get("state", "UNAVAILABLE"),
        "working_orders_freshness": orders_section.get("freshness"),
        "working_orders": orders_section.get("rows", []),
    }
    return {"state": "AVAILABLE", "reason": snapshot.get("reason"), "data": data}


def collect(session=None, journal_token=None):
    result = {'health': read(ENDPOINTS['health'], timeout=5)}
    result['portfolio_status'] = read_portfolio_status()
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
