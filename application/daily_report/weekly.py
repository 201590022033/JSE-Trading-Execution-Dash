"""Summarize last week's retained daily snapshots, never fresh live queries."""
from datetime import date, timedelta
from collections import Counter
from decimal import Decimal, InvalidOperation
from .report import trading_day


def summarize(snapshots, monday):
    if monday.weekday() != 0:
        return None
    snapshots = list(snapshots)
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
    ambiguous = 0
    watch_days, incidents = {}, []
    trades, identified_trades, issuer_items, headlines = [], {}, {}, {}
    for day, report in sorted(days.items()):
        for event in report.get('scorecard', []):
            tiers[event.get('tier', 'UNKNOWN')] += 1
            outcome = event.get('outcome', 'NO DATA')
            if outcome == 'AMBIGUOUS':
                ambiguous += 1
                outcome = 'STOPPED'
            outcomes[outcome] += 1
        watch_days[day.isoformat()] = sorted(c['instrument'] for c in report.get('cards', []) if c.get('in_top5') and c.get('instrument'))
        incidents.extend(f'{day}: {warning}' for warning in report.get('warnings', []))
        for trade in report.get('trades') or []:
            key = trade.get('report_trade_id')
            # Do not merge unrelated trades when a stable identity is missing.
            if key:
                previous = identified_trades.get(key)
                if previous is None or (not previous.get('closed_at') and trade.get('closed_at')):
                    identified_trades[key] = trade
            else:
                trades.append(trade)
        for item in report.get('issuer_items', []):
            key = (item.get('url'), item.get('headline'), item.get('observed_at'))
            issuer_items[key] = item
        for item in report.get('headlines', []):
            key = (item.get('url'), item.get('headline'), item.get('timestamp'))
            headlines[key] = item
    expected = [start + timedelta(days=n) for n in range(5) if trading_day(start + timedelta(days=n)) is True]
    calendar_unknown = any(trading_day(start + timedelta(days=n)) is None for n in range(5))
    missing = [day.isoformat() for day in expected if day not in days]
    lists = list(watch_days.values())
    stayed = sorted(set.intersection(*(set(x) for x in lists))) if expected and len(lists) == len(expected) and not calendar_unknown else None
    complete = set(days) == set(expected) and not calendar_unknown
    watch_complete = complete and all((report.get('source_states') or {}).get('watches') == 'AVAILABLE' for report in days.values())
    # The endpoint limit and retained-only store do not prove that no historical
    # events were pruned; do not assert exhaustive weekly alert coverage.
    alert_complete = False
    if not watch_complete:
        stayed = None
    trade_complete = complete and all(report.get('trades') is not None and not report.get('trade_gap') for report in days.values())
    trades.extend(identified_trades.values())
    closed = [trade for trade in trades if trade.get('closed_at')]
    currencies = {str(trade.get('account_currency') or '').upper() for trade in closed}
    currency = next(iter(currencies)) if len(currencies) == 1 and '' not in currencies else None
    try:
        net = (sum((Decimal(str(t['net_pnl'])) for t in closed), Decimal(0))
               if trade_complete and closed and currency and all(t.get('net_pnl') is not None for t in closed) else None)
        total_r = (sum((Decimal(str(t['r_multiple'])) for t in closed), Decimal(0))
                   if trade_complete and closed and all(t.get('r_multiple') is not None for t in closed) else None)
        if net is not None and not net.is_finite(): net = None
        if total_r is not None and not total_r.is_finite(): total_r = None
    except (InvalidOperation, TypeError, ValueError):
        net, total_r = None, None
    last_report = days[max(days)] if days else None
    week_end = (monday + timedelta(days=6)).isoformat()
    week_ahead = [event for event in (last_report or {}).get('events_upcoming', [])
                  if event.get('event_date') and monday.isoformat() <= event['event_date'] <= week_end]
    calendar_available = bool(last_report and (last_report.get('source_states') or {}).get('calendar') == 'AVAILABLE')
    first, last = (set(lists[0]), set(lists[-1])) if lists else (set(), set())
    turnover = {'entered': sorted(last-first), 'left': sorted(first-last)} if watch_complete and lists else None
    weekly_turnover = None
    if watch_complete and lists:
        entered, left = set(), set()
        for before, after in zip(lists, lists[1:]):
            entered.update(set(after) - set(before))
            left.update(set(before) - set(after))
        previous_day = start - timedelta(days=1)
        while trading_day(previous_day) is False:
            previous_day -= timedelta(days=1)
        preceding = []
        if trading_day(previous_day) is True:
            preceding = [report for report in snapshots if isinstance(report, dict) and report.get('session') == previous_day.isoformat()
                         and not report.get('dashboard_unreachable')
                         and (report.get('source_states') or {}).get('watches') == 'AVAILABLE'
                         and isinstance(report.get('cards'), list)
                         and all(isinstance(card, dict) for card in report['cards'])
                         and isinstance(report.get('generated_at'), str)]
        opening_known = bool(preceding)
        if preceding:
            previous = max(preceding, key=lambda report: report['generated_at'])
            prior = {card['instrument'] for card in previous.get('cards', [])
                     if card.get('in_top5') and card.get('instrument')}
            entered.update(set(lists[0]) - prior)
            left.update(prior - set(lists[0]))
        weekly_turnover = {'entered': sorted(entered), 'left': sorted(left),
                           'opening_transition_known': opening_known}
    sens_count = sum(x.get('source_kind') == 'RETAINED_SENS' for x in issuer_items.values())
    top_headlines = sorted(headlines.values(), key=lambda x: -(x.get('attention', {}).get('score') or 0))[:5]
    unmatched = sum(bool((item.get('attention') or {}).get('unmapped')) for item in headlines.values())
    if not trade_complete:
        trade_text = 'no data or incomplete'
    elif not closed:
        trade_text = '0 closed; no completed trade result this week'
    elif net is None:
        trade_text = f'{len(closed)} closed; net result no data (mixed/unknown currency or incomplete values)'
    elif currency == 'ZAR':
        trade_text = f'{len(closed)} closed, net R{net}, total R {total_r if total_r is not None else "unknown"}'
    else:
        trade_text = f'{len(closed)} closed, net {currency} {net}; ZAR conversion unavailable, total R {total_r if total_r is not None else "unknown"}'
    turnover_text = (f"entered {', '.join(weekly_turnover['entered']) or 'none'}; left {', '.join(weekly_turnover['left']) or 'none'}"
                     + ('' if weekly_turnover['opening_transition_known'] else '; opening comparison unavailable')
                     if weekly_turnover is not None else 'unknown')
    digest = (f"Week {start}–{end}: {len(days)} daily snapshots; alerts {dict(tiers)}; outcomes {dict(outcomes)} "
              f"({'complete snapshot coverage' if alert_complete else 'partial or unknown coverage'}). "
              f"Top 5 weekly entries/exits {turnover_text}, stayed {stayed if stayed is not None else 'unknown'}. "
              f"Trades {trade_text}; at least {sens_count} retained issuer SENS. "
              f"Events ahead {week_ahead if calendar_available else 'unknown'}. Health incidents: {len(incidents)} recorded. "
              f"Missing snapshots: {', '.join(missing) or 'none'}. Research observations only.")[:1500]
    return {'start': start.isoformat(), 'end': end.isoformat(), 'snapshots': len(days),
            'missing_sessions': missing, 'calendar_unknown': calendar_unknown, 'tiers': dict(tiers), 'outcomes': dict(outcomes), 'ambiguous_in_stopped': ambiguous, 'alert_coverage_complete': alert_complete,
            'top5_by_session': watch_days, 'stayed_all_week': stayed, 'turnover_first_to_last': turnover,
            'turnover_all_week': weekly_turnover,
            'incidents': incidents,
            'trade_summary': ({'closed': len(closed), 'currency': currency,
                               'net_pnl': str(net) if net is not None else None,
                               'total_r': str(total_r) if total_r is not None else None}
                              if trade_complete else None),
            'sens_summary': {'retained_issuer_sens_at_least': sens_count, 'retained_issuer_items_at_least': len(issuer_items),
                             'passing_headlines_at_least': len(headlines), 'unmapped_passing_at_least': unmatched,
                             'highest_attention': [{'headline': h.get('headline'), 'source': h.get('source'),
                                                    'attention_score': (h.get('attention') or {}).get('score'),
                                                    'url': h.get('url')} for h in top_headlines]} if days else None,
            'events_week_ahead': week_ahead if calendar_available else None, 'digest': digest}
