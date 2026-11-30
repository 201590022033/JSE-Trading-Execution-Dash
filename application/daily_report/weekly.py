"""Summarize last week's retained daily snapshots, never fresh live queries."""
from datetime import date, timedelta
from collections import Counter
from .report import trading_day


def summarize(snapshots, monday):
    if monday.weekday() != 0:
        return None
    start, end = monday - timedelta(days=7), monday - timedelta(days=3)
    days = {}
    for report in snapshots:
        try:
            session = date.fromisoformat(report['session'])
            if start <= session <= end and not report.get('dashboard_unreachable'):
                old = days.get(session)
                if old is None or report['generated_at'] > old['generated_at']:
                    days[session] = report
        except (ValueError, KeyError, TypeError):
            continue
    outcomes, tiers = Counter(), Counter()
    watch_days, incidents = {}, []
    for day, report in sorted(days.items()):
        for event in report.get('scorecard', []):
            tiers[event.get('tier', 'UNKNOWN')] += 1
            outcomes[event.get('outcome', 'NO DATA')] += 1
        watch_days[day.isoformat()] = sorted(c['instrument'] for c in report.get('cards', []) if c.get('in_top5') and c.get('instrument'))
        incidents.extend(f'{day}: {warning}' for warning in report.get('warnings', []))
    expected = [start + timedelta(days=n) for n in range(5) if trading_day(start + timedelta(days=n)) is True]
    calendar_unknown = any(trading_day(start + timedelta(days=n)) is None for n in range(5))
    missing = [day.isoformat() for day in expected if day not in days]
    lists = list(watch_days.values())
    stayed = sorted(set.intersection(*(set(x) for x in lists))) if expected and len(lists) == len(expected) and not calendar_unknown else None
    digest = (f"Week {start}–{end}: {len(days)} daily snapshots; tiers {dict(tiers)}; outcomes {dict(outcomes)}. "
              f"Top 5 observed by session: {watch_days}. Missing snapshots: {', '.join(missing) or 'none'}. "
              'Trades, SENS volume, weekly events and data incidents require the detailed report; '
              'missing inputs are not zero. Research observations only.')[:1500]
    return {'start': start.isoformat(), 'end': end.isoformat(), 'snapshots': len(days),
            'missing_sessions': missing, 'calendar_unknown': calendar_unknown, 'tiers': dict(tiers), 'outcomes': dict(outcomes),
            'top5_by_session': watch_days, 'stayed_all_week': stayed, 'incidents': incidents,
            'trade_summary': None, 'sens_summary': None, 'events_week_ahead': None, 'digest': digest}
