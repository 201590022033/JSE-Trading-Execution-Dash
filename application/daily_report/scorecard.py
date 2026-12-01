"""Descriptive alert outcomes from retained, ordered five-minute bars.

These are hypothetical reference outcomes, not fills. A bar starting before
the event was recorded is never used as a subsequent bar.
"""
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation

SAST = timezone(timedelta(hours=2))


def _instant(value):
    t = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if t.utcoffset() is None:
        raise ValueError('missing timezone')
    return t.astimezone(timezone.utc)


def _number(value):
    try:
        n = Decimal(str(value))
        return n if n.is_finite() and n > 0 else None
    except (InvalidOperation, ValueError, TypeError):
        return None


def _field(bar, name):
    field = (bar.get('fields') or {}).get(name)
    if not isinstance(field, dict) or field.get('state') != 'AVAILABLE':
        return None
    return _number((field.get('selected') or {}).get('value'))


def tier(trace):
    rules = trace.get('rules')
    if not isinstance(rules, list) or len(rules) != 5:
        return 'UNKNOWN'
    count = sum(rule.get('state') == 'PASS' for rule in rules)
    if count == 5:
        return 'FULL'
    if count == 4:
        return 'STRONG'
    if count == 3 and sum(bool(r.get('mandatory')) for r in rules) == 3 and all(r.get('state') == 'PASS' for r in rules if r.get('mandatory')):
        return 'BASIC'
    return 'UNKNOWN'


def score_event(event, bars):
    """Score up to three complete subsequent bars; uncertainty is explicit."""
    trace = event.get('trace') or {}
    result = {'id': event.get('id'), 'event_kind': event.get('event_kind', 'STATE_CHANGE'), 'instrument': event.get('instrument'),
              'observed_at': event.get('observed_at'), 'tier': tier(trace),
              'outcome': 'NO DATA', 'missing_bars': None, 'bars_used': [],
              'trigger': None, 'stop': None, 'target': None,
              'best_rand': None, 'worst_rand': None, 'best_r': None,
              'worst_r': None, 'close_vs_trigger': None,
              'rules': [{k: rule.get(k) for k in ('id', 'state', 'value', 'threshold')}
                        for rule in trace.get('rules', []) if isinstance(rule, dict)],
              'reason': 'MISSING_OR_INVALID_TRACE'}
    try:
        observed = _instant(event['observed_at'])
        plan = trace['component_plan']
        trigger, stop, target = (_number(plan.get(k)) for k in ('reference_close', 'stop_price', 'target_price'))
        if not trigger or not stop or not target or not stop < trigger < target:
            return result
        result.update(trigger=str(trigger), stop=str(stop), target=str(target))
        # The next full five-minute interval begins at or after observation.
        local = observed.astimezone(SAST)
        start = local.replace(second=0, microsecond=0)
        start -= timedelta(minutes=start.minute % 5)
        if start < local:
            start += timedelta(minutes=5)
        end_of_session = local.replace(hour=17, minute=0, second=0, microsecond=0)
        expected = []
        while len(expected) < 3 and start < end_of_session:
            expected.append(start.astimezone(timezone.utc))
            start += timedelta(minutes=5)
        if not expected:
            result['reason'] = 'NO_SUBSEQUENT_SESSION_BAR'
            return result
        indexed = {}
        for bar in bars:
            if bar.get('interval_minutes') != 5 or bar.get('provisional'):
                continue
            try:
                stamp = _instant(bar['bar_start'])
                if _instant(bar['bar_end']) != stamp + timedelta(minutes=5):
                    continue
                indexed.setdefault(stamp, []).append(bar)
            except (ValueError, KeyError, TypeError):
                continue
        selected = []
        for stamp in expected:
            matches = indexed.get(stamp, [])
            if len(matches) != 1:
                selected.append(None)
                continue
            bar = matches[0]
            high, low, close = (_field(bar, name) for name in ('high', 'low', 'close'))
            selected.append((bar, high, low, close) if high and low and close and low <= close <= high else None)
        result['missing_bars'] = sum(row is None for row in selected)
        result['bars_used'] = [row[0] for row in selected if row is not None]
        if result['missing_bars']:
            # A hit before the first gap remains ordered, but the excursion
            # statistics cannot represent the full horizon.
            for row in selected:
                if row is None:
                    break
                _, high, low, _ = row
                if low <= stop and high >= target:
                    result.update(outcome='AMBIGUOUS', reason='POST_OUTCOME_GAP')
                    return result
                if low <= stop:
                    result.update(outcome='STOPPED', reason='POST_OUTCOME_GAP')
                    return result
                if high >= target:
                    result.update(outcome='RAN', reason='POST_OUTCOME_GAP')
                    return result
            result['reason'] = 'MISSING_OR_DISPUTED_BARS'
            return result
        highs = [row[1] for row in selected]
        lows = [row[2] for row in selected]
        risk = trigger - stop
        best, worst = max(highs) - trigger, min(lows) - trigger
        result.update(best_rand=str(best), worst_rand=str(worst), best_r=str(best/risk),
                      worst_r=str(worst/risk), close_vs_trigger=str(selected[-1][3]-trigger),
                      reason=None, outcome='FIZZLED')
        for _, high, low, _ in selected:
            if low <= stop and high >= target:
                result['outcome'] = 'AMBIGUOUS'
                break
            if low <= stop:
                result['outcome'] = 'STOPPED'
                break
            if high >= target:
                result['outcome'] = 'RAN'
                break
        return result
    except (ValueError, KeyError, TypeError, OverflowError):
        return result
