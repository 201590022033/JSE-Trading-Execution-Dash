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
    if not matched and not sector and item.get('scope') == 'macro':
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
            'matched_watches': matched, 'sector_match': sector, 'unmapped': not matched and not sector,
            'unclassified': item_type is None, 'item_type': item_type[0] if item_type else None,
            'label': 'Attention score, display only. Not materiality, not a prediction.'}


def select_headlines(items, watches, previous_close, config=None, policies=None):
    config = config or settings()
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
    selected, omitted, omitted_watched, model_excluded, below_floor = [], 0, 0, 0, 0
    for item in items:
        source_name = str(item.get('source') or '').strip().casefold()
        matches = registry.get(source_name, [])
        source = None
        if len(matches) == 1:
            policy = matches[0]
            authority = config.get('authority_by_tier', {}).get(str(policy.get('authority_tier')))
            weight = policy.get('weight')
            if (isinstance(authority, (int, float)) and not isinstance(authority, bool) and isfinite(authority)
                    and 0 <= authority <= 1 and isinstance(weight, (int, float)) and not isinstance(weight, bool)
                    and isfinite(weight) and 0 <= weight <= 1):
                source = {'authority_score': authority, 'weight': weight}
        rank = attention(item, watches, previous_close, source=source, config=config)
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
