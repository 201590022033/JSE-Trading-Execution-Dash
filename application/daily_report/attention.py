"""Display-only reading order; does not change sentiment or trading weights."""
from datetime import datetime
import json
from pathlib import Path
import re
from math import isfinite


def settings():
    return json.loads(Path(__file__).with_name('attention.json').read_text(encoding='utf-8'))


def _contains(text, term):
    return bool(term and re.search(r'(?<!\w)' + re.escape(term) + r'(?!\w)', text, re.IGNORECASE))


def attention(item, watches, previous_close, source=None, corroborated=None, config=None):
    config = config or settings()
    title = str(item.get('headline') or item.get('title') or '')
    matched = [w['instrument'] for w in watches if w.get('instrument') and
               (_contains(title, w['instrument']) or _contains(title, w.get('name', '')))]
    sector = any(_contains(title, w.get('sector', '')) for w in watches)
    item_type = next(((key, value) for key, value in config['headline_types'].items()
                      if _contains(title, key)), None)
    components = {'issuer_match': 1.0 if matched else 0.4 if sector else None,
                  'item_type': item_type[1] if item_type else config['unclassified_value'],
                  'source_authority': None, 'recency': None, 'corroboration': None}
    # A macro classification must come from explicit mapping, never guess from
    # the absence of an issuer match.
    macro_names = {str(name).upper() for name in config.get('macro_assets', [])}
    mentioned_assets = {str(asset.get('name') or '').upper() for asset in item.get('assets', [])
                        if isinstance(asset, dict)} if isinstance(item.get('assets'), list) else set()
    macro_context = (not matched and not sector and
                     (item.get('scope') == 'macro' or bool(macro_names & mentioned_assets)))
    if macro_context:
        components['issuer_match'] = 0.2
    elif not matched and not sector:
        components['issuer_match'] = 0.0
    if source and isinstance(source.get('authority_score'), (int, float)) and isinstance(source.get('weight'), (int, float)):
        components['source_authority'] = max(0.0, min(1.0, source['authority_score'] * source['weight']))
    # Published time and receipt time are different; only use an explicitly
    # supplied receipt/acquisition clock for arrival after the close.
    if previous_close and item.get('received_at'):
        try:
            arrival = datetime.fromisoformat(item['received_at'].replace('Z', '+00:00'))
            if arrival.utcoffset() is not None:
                components['recency'] = 1.0 if arrival >= previous_close else 0.0
        except (TypeError, ValueError):
            pass
    if isinstance(corroborated, bool):
        components['corroboration'] = float(corroborated)
    weights = {name: config['weights']['W_' + name.upper()] for name in components}
    denominator = sum(weights[k] for k, v in components.items() if v is not None)
    score = round(100 * sum(weights[k] * v for k, v in components.items() if v is not None) / denominator, 1) if denominator else None
    return {'score': score, 'components': components, 'components_used': sum(v is not None for v in components.values()),
            'matched_watches': matched, 'sector_match': sector,
            'unmapped': not matched and not sector and not macro_context,
            'unclassified': item_type is None, 'item_type': item_type[0] if item_type else None,
            'label': 'Attention score, display only. Not materiality, not a prediction.'}


def _source_policy(item, registry):
    matches = {}
    for value in (item.get('source_id'), item.get('source'), item.get('source_name')):
        if isinstance(value, str) and value.strip():
            for policy in registry.get(value.strip().casefold(), []):
                key = str(policy.get('source_id') or policy.get('source_name') or '').casefold()
                if key:
                    matches[key] = policy
    return next(iter(matches.values())) if len(matches) == 1 else None


def _source_group(policy, config):
    source_id = str((policy or {}).get('source_id') or '').strip().casefold()
    if not source_id:
        return None
    groups = config.get('source_independence_groups') or {}
    return str(groups.get(source_id, source_id)).strip().casefold() or None


def _headline_key(item):
    title = item.get('headline') or item.get('title')
    if not isinstance(title, str) or not title.strip():
        return None
    return re.sub(r'\s+', ' ', title).strip().casefold()


def select_headlines(items, watches, previous_close, config=None, policies=None):
    config = config or settings()
    items = list(items or [])
    registry = {}
    for policy in policies or []:
        if not isinstance(policy, dict):
            continue
        aliases = {alias.strip().casefold() for alias in (policy.get('source_id'), policy.get('source_name'))
                   if isinstance(alias, str) and alias.strip()}
        for alias in aliases:
            registry.setdefault(alias, []).append(policy)
    # The retained scanner uses this exact source name for Moneyweb's SENS feed.
    if len(registry.get('moneyweb_sens', [])) == 1:
        registry['jse sens (via moneyweb)'] = registry['moneyweb_sens']
    policy_rows = [_source_policy(item, registry) for item in items]
    source_groups, unknown_sources = {}, {}
    for item, policy in zip(items, policy_rows):
        key = _headline_key(item)
        if key is None:
            continue
        group = _source_group(policy, config)
        if group:
            source_groups.setdefault(key, set()).add(group)
        else:
            unknown_sources[key] = unknown_sources.get(key, 0) + 1
    selected, omitted, omitted_watched, model_excluded, below_floor = [], 0, 0, 0, 0
    for index, item in enumerate(items):
        policy = policy_rows[index]
        source = None
        if policy:
            authority = config.get('authority_by_tier', {}).get(str(policy.get('authority_tier')))
            weight = policy.get('weight')
            if (isinstance(authority, (int, float)) and not isinstance(authority, bool) and isfinite(authority)
                    and 0 <= authority <= 1 and isinstance(weight, (int, float)) and not isinstance(weight, bool)
                    and isfinite(weight) and 0 <= weight <= 1):
                source = {'authority_score': authority, 'weight': weight}
        key = _headline_key(item)
        known_groups = source_groups.get(key, set()) if key else set()
        corroborated = (True if len(known_groups) > 1 else
                        False if known_groups and not unknown_sources.get(key, 0) else None)
        rank = attention(item, watches, previous_close, source=source,
                         corroborated=corroborated, config=config)
        try:
            score = float(item['score'])
            passes = item.get('sentiment', '').lower() in ('bullish', 'bearish') and abs(score) > config['NEWS_SENTIMENT_MIN_ABS'] and -1 <= score <= 1
        except (KeyError, ValueError, TypeError):
            passes = False
        if not passes:
            omitted += 1
            omitted_watched += bool(rank['matched_watches'])
            continue
        if config['NEWS_REQUIRE_MODEL_ANALYSIS'] and item.get('analysis_provider') in (None, '', 'keywords', 'unknown'):
            model_excluded += 1
            continue
        if rank['score'] is not None and rank['score'] < config['display_floor']:
            below_floor += 1
            continue
        selected.append({'item': item, 'attention': rank})
    def ordering(row):
        watched = bool(row['attention']['matched_watches'] or row['attention']['sector_match'])
        sens = (str(row['item'].get('kind', '')).upper() == 'SENS' or
                str(row['item'].get('source', '')).upper().startswith('JSE SENS'))
        return (0 if watched and sens else 1 if watched else 2,
                -float(row['attention']['score'] or 0), str(row['item'].get('headline', '')))
    selected.sort(key=ordering)
    return {'items': selected[:12], 'more_passing': max(0, len(selected)-12),
            'not_shown': omitted, 'not_shown_watched': omitted_watched, 'model_excluded': model_excluded,
            'below_display_floor': below_floor}
