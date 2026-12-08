"""Owner-selected J200 share universe. Retained evidence is never deleted.

This is selection policy from 4 December 2026, not reconstructed historical
index membership, a liquidity guarantee, or broker entitlement.
"""
from datetime import date, datetime, timezone
from functools import lru_cache
from pathlib import Path
import json

MANIFEST = Path(__file__).resolve().parent / 'config/jse_top40_universe.json'
ALIASES = {'BHP':'BHG', 'SASOL':'SOL', 'IMPJ':'IMP', 'SHPJ':'SHP', 'ABSPJ':'ABG'}
BENCHMARKS = frozenset({'ETF_STX40','ETF_STXFIN','ETF_STXRES','ETF_STXIND'})


@lru_cache(maxsize=4)
def _load(stamp):
    value = json.loads(MANIFEST.read_text(encoding='utf-8'))
    members = value['members']
    if value['schema'] != 'jse-top40-universe-v1' or len({m['symbol'] for m in members}) != len(members) or not members:
        raise ValueError('invalid J200 universe manifest')
    return value


def policy():
    return _load(MANIFEST.stat().st_mtime_ns)


def symbol(value):
    key = str(value or '').strip().upper()
    for suffix in ('.JO', '.JSE', '.XJSE'):
        if key.endswith(suffix): key = key[:-len(suffix)]
    return ALIASES.get(key, key)


def share_eligible(value, *, as_of=None, isin=None):
    """Use current membership for new work; preserve pre-policy evaluations."""
    manifest = policy()
    when = as_of or datetime.now(timezone.utc)
    day = when.date() if isinstance(when, datetime) else when if isinstance(when, date) else date.fromisoformat(str(when)[:10])
    if day.isoformat() < manifest['effective_from']:
        return True  # legacy evaluation, NOT a claim of historical J200 membership
    key = symbol(value)
    member = next((m for m in manifest['members'] if m['symbol'] == key), None)
    if isin:
        match = next((m for m in manifest['members'] if m.get('isin') == isin), None)
        return bool(match and (not key or match['symbol'] == key))
    return member is not None


def instrument_eligible(value, instrument_type='cash_equity', *, underlying=None, as_of=None):
    kind = instrument_type.lower()
    if kind in ('cash_equity', 'equity', 'cash_share'):
        return share_eligible(value, as_of=as_of)
    if kind in ('cfd','single_stock_future','ssf'):
        return bool(underlying) and share_eligible(underlying, as_of=as_of)
    # Non-share instruments retain their existing registered capabilities.
    # In particular ALMI/ALSI contracts are not checked against a share list.
    return True


def eligible_watches(watches, *, as_of=None):
    """Drop excluded share requests; retain only established context benchmarks."""
    result = []
    for watch in watches:
        if share_eligible(watch['instrument'], as_of=as_of):
            item = dict(watch)
            if item.get('benchmark') and item['benchmark'] not in BENCHMARKS:
                item.pop('benchmark')
            result.append(item)
    return result


def summary():
    item = policy()
    return {k:item[k] for k in ('policy_id','index_code','effective_from','observed_on','next_review_on','membership_basis','historical_membership_available')} | {
        'member_count':len(item['members']), 'members':item['members'], 'sources':item['sources'],
        'review_due':datetime.now(timezone.utc).date().isoformat() >= item['next_review_on'],
        'live_execution':False}
