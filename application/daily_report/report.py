"""Build and render a gap-tolerant, research-only morning report."""
from datetime import datetime, timedelta, timezone
from html import escape
from .attention import select_headlines
from .scorecard import score_event
from application.opportunities.session_freshness import HOLIDAYS_2026, latest_expected_session

SAST = timezone(timedelta(hours=2))


def trading_day(day):
    if day.year != 2026:
        return None
    return day.weekday() < 5 and day.isoformat() not in HOLIDAYS_2026


def _data(sources, key):
    item = sources.get(key) or {}
    return item.get('data', {}) if item.get('state') == 'AVAILABLE' else {}


def _local_date(value):
    try:
        dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
        return dt.astimezone(SAST).date().isoformat() if dt.utcoffset() is not None else None
    except (ValueError, TypeError, AttributeError):
        return None


def build(sources, now, previous=None):
    if now.utcoffset() is None:
        raise ValueError('aware report time required')
    local = now.astimezone(SAST)
    session = latest_expected_session(now)
    if not session:
        raise ValueError('JSE calendar not verified for this date')
    if not _data(sources, 'health'):
        return {'schema': 'daily-report-v1', 'generated_at': now.isoformat(), 'session': session,
                'dashboard_unreachable': True, 'warnings': ['Dashboard unreachable; report data unavailable.']}
    watch_rows = _data(sources, 'watches').get('watches', [])
    watch_rows = sorted((w for w in watch_rows if w.get('in_top5') or w.get('pinned')),
                        key=lambda w: (not bool(w.get('in_top5')), w.get('rank') or 999, w.get('instrument', '')))
    swing = _data(sources, 'swing').get('evaluations', {})
    warnings = [f'{key}: no data' for key in ('watches', 'swing', 'monitor', 'freshness', 'news', 'calendar')
                if (sources.get(key) or {}).get('state') != 'AVAILABLE']
    cards = []
    for watch in watch_rows:
        instrument = watch.get('instrument')
        daily = watch.get('daily') or {}
        evaluation = swing.get(instrument) or {}
        quote_source = (sources.get('quotes') or {}).get(instrument, {})
        quote = quote_source.get('data', {}).get('typed_status', {}).get('fields', {}).get('last', {})
        quote_date = _local_date(quote.get('source_time'))
        quote_status = quote.get('status')
        if quote_date and quote_date != local.date().isoformat():
            quote_label = f'quote stale since {quote_date}'
            warnings.append(f'{instrument} {quote_label}')
        elif quote_date == local.date().isoformat() and quote_status == 'LIVE':
            quote_label = f"live quote R{quote.get('value')} at {quote.get('source_time')}"
        else:
            quote_label = 'quote no data' if not quote_date else f'quote {quote_status or "unknown"}; source date {quote_date}'
        evidence = (sources.get('evidence') or {}).get(instrument, {}).get('data', {})
        momentum = evidence.get('momentum_state') or {}
        pullback = evidence.get('breakout_pullback') or {}
        if daily.get('latest_session') != session:
            warnings.append(f"{instrument} daily data stale or unavailable: {daily.get('latest_session') or 'no data'}")
        rules = evaluation.get('rules') or []
        ordinary = [r for r in rules if r.get('id') not in ('breakout20', 'ema20_reclaim')]
        alternatives = [r for r in rules if r.get('id') in ('breakout20', 'ema20_reclaim')]
        if len(alternatives) == 2:
            states = [r.get('state') for r in alternatives]
            state = 'PASS' if 'PASS' in states else 'UNKNOWN' if 'UNKNOWN' in states else 'FAIL'
            ordinary.append({'id': 'breakout_or_reclaim', 'state': state})
        close = next((r.get('value') for r in rules if r.get('id') == 'ema_uptrend'), None)
        cards.append({'instrument': instrument, 'state': watch.get('state'),
                      'rank': watch.get('rank'), 'pinned': bool(watch.get('pinned')),
                      'in_top5': bool(watch.get('in_top5')), 'session': evaluation.get('session'),
                      'passed': evaluation.get('passed'), 'applicable': evaluation.get('applicable'),
                      'failures': [r.get('id') for r in ordinary if r.get('state') == 'FAIL'],
                      'unknown_rules': [r.get('id') for r in ordinary if r.get('state') == 'UNKNOWN'],
                      'close': close,
                      'momentum': momentum.get('exhaustion_label'), 'quote': quote_label,
                      'pullback': {k: pullback.get(k) for k in ('state', 'components_evaluable', 'components_total', 'score', 'data_quality')},
                      'reference_plan': None})
    previous_cards = (previous or {}).get('cards', [])
    prior = {c['instrument']: c for c in previous_cards if c.get('in_top5')}
    current = {c['instrument']: c for c in cards if c.get('in_top5')}
    changes = None if previous is None else {'entered': sorted(current.keys()-prior.keys()),
               'left': sorted(prior.keys()-current.keys()),
               'state_changes': [f"{c['instrument']}: {prior[c['instrument']].get('state')} → {c.get('state')}"
                                 for c in cards if c['instrument'] in prior and c.get('state') != prior[c['instrument']].get('state')]}
    monitor = _data(sources, 'monitor')
    if len(monitor.get('events', [])) >= 100:
        warnings.append('Monitor endpoint returned its 100-event limit; older alerts may be missing')
    if not monitor.get('worker_running'):
        warnings.append('5-minute monitor not running or status unavailable')
    scored = []
    for event in monitor.get('events', []):
        if _local_date(event.get('observed_at')) != session:
            continue
        intraday = (sources.get('intraday') or {}).get(event.get('instrument'), {})
        bars = intraday.get('data', {}).get('bars', []) if intraday.get('state') == 'AVAILABLE' else []
        scored.append(score_event(event, bars))
    news = _data(sources, 'news').get('data') or {}
    if news.get('analysis_method') == 'keywords' or any(x.get('analysis_provider') == 'keywords' for x in news.get('items', [])):
        warnings.append('News analysis includes keyword fallback; sentiment can be misleading')
    news_selection = select_headlines(news.get('items', []), watch_rows, None)
    events = [dict(title=e.get('title'), event_date=e.get('event_date'), state=e.get('state'))
              for e in _data(sources, 'calendar').get('events', []) if e.get('event_date') == local.date().isoformat()]
    # Only publish a narrow allowlist: provider data can contain unrelated
    # information and report snapshots must not store credentials or accounts.
    headlines = []
    for row in news_selection['items']:
        item = row['item']
        headlines.append({'headline': item.get('headline'), 'source': item.get('source'), 'url': item.get('url'),
                          'timestamp': item.get('timestamp'), 'timestamp_kind': item.get('timestamp_kind'),
                          'sentiment': item.get('sentiment'), 'score': item.get('score'),
                          'analysis_provider': item.get('analysis_provider'), 'attention': row['attention']})
    return {'schema': 'daily-report-v1', 'generated_at': now.isoformat(), 'session': session,
            'dashboard_unreachable': False, 'warnings': warnings, 'cards': cards, 'changes': changes,
            'events_today': events, 'scorecard': scored, 'headlines': headlines,
            'headline_counts': {k: v for k, v in news_selection.items() if k != 'items'},
            'news_window': 'Receipt times unavailable; retained headlines shown, reporting window unverified.',
            'monitor_running': monitor.get('worker_running'), 'monitor_available': bool(monitor), 'trades': None,
            'trade_gap': 'Manual journal requires portfolio authorization; no trade data retrieved.',
            'source_states': {k: (sources.get(k) or {}).get('state', 'UNAVAILABLE') for k in
                              ('watches', 'swing', 'monitor', 'freshness', 'news', 'calendar')}}


def render(report):
    session = report['session']
    if report.get('dashboard_unreachable'):
        subject = f'JSE Dash · dashboard unreachable · covers {session}'
        text = 'Dashboard unreachable. The morning report could not retrieve local data.\n'
        return subject, text, '<html><body><p>Dashboard unreachable. The morning report could not retrieve local data.</p></body></html>'
    counts = ({k: sum(1 for e in report['scorecard'] if e['tier'] == k) for k in ('FULL','STRONG','BASIC','UNKNOWN')}
              if report.get('monitor_available') else None)
    changes = report['changes']
    turnover = len(changes['entered']) + len(changes['left']) if changes is not None else None
    report_date = datetime.fromisoformat(report['generated_at']).astimezone(SAST).strftime('%A %Y-%m-%d')
    subject = f"JSE Dash · {report_date} (covers {session}) · {sum(counts.values()) if counts is not None else 'unknown'} alerts · Top 5 changed {turnover if turnover is not None else 'unknown'} · SENS no data"
    lines = [subject, '', f"Alerts: {counts if counts is not None else 'no data'}; journal entries: no data; data warnings: {len(report['warnings'])}"]
    weekly = report.get('weekly')
    if weekly:
        lines += ['', 'LAST WEEK IN REVIEW',
                  f"{weekly['start']} to {weekly['end']} · {weekly['snapshots']} delivered daily snapshots · missing: {', '.join(weekly['missing_sessions']) or 'none'}",
                  f"Alerts by tier: {weekly['tiers']}; outcomes: {weekly['outcomes']}; fewer than 30 per cell: too few to judge.",
                  f"Top 5 by session: {weekly['top5_by_session']}; stayed all week: {weekly['stayed_all_week'] if weekly['stayed_all_week'] is not None else 'no data'}",
                  'Trades, SENS volume and events for the week ahead: no data.',
                  f"Data health incidents: {weekly['incidents'] if weekly['incidents'] else 'none recorded in available snapshots'}"]
    lines += ['', 'DATA WARNINGS'] + (report['warnings'] or ['None.'])
    lines += ['', 'CHANGES SINCE PREVIOUS REPORT']
    if changes is None:
        lines.append('No previous report snapshot available.')
    elif not any(changes.values()):
        lines.append('No changes.')
    else:
        lines += [f"Entered: {', '.join(changes['entered']) or 'none'}; left: {', '.join(changes['left']) or 'none'}"] + changes['state_changes']
    lines += ['', 'TODAY AT A GLANCE'] + ([f"{e['event_date']} · {e['title']} · {e['state']}" for e in report['events_today']] or ['No events available.'])
    lines += ['', 'WATCHED SHARES']
    for c in report['cards']:
        p = c.get('pullback') or {}
        lines.append(f"{c['instrument']} · {c['state']} · {c['passed'] if c['passed'] is not None else 'no data'}/{c['applicable'] if c['applicable'] is not None else 'no data'} · fails: {', '.join(c['failures']) or 'none recorded'} · unknown: {', '.join(c['unknown_rules']) or 'none'} · close R{c['close'] if c['close'] is not None else 'no data'} ({c['session'] or 'date unknown'}) · momentum: {c['momentum'] or 'no data'} · breakout/pullback: {p.get('state') or 'no data'}, {p.get('components_evaluable') if p.get('components_evaluable') is not None else 'no data'} of {p.get('components_total') if p.get('components_total') is not None else 5} components, research rank {p.get('score') if p.get('score') is not None else 'no data'} · {c['quote']}")
        if c['pinned'] or c['state'] in ('DEVELOPING', 'ENTRY_MET'):
            lines.append('Conditional reference plan: no data; not an instruction.')
    if not report['cards']:
        lines.append('No watch data.')
    lines += ['', 'ALERT SCORECARD', 'Hypothetical reference outcomes; no fills or costs. Ambiguous bars count as stopped.']
    for row in report['scorecard']:
        if row['tier'] in ('FULL', 'STRONG', 'UNKNOWN'):
            lines.append(f"{row['observed_at']} · {row['instrument']} · {row['tier']} · {row['outcome']} · trigger {row['trigger']} · stop {row['stop']} · target {row['target']} · best {row['best_rand']} ({row['best_r']}R) · worst {row['worst_rand']} ({row['worst_r']}R) · close versus trigger {row['close_vs_trigger']} · missing {row['missing_bars']} · rules {row['rules']}")
    lines.append(f"BASIC: {counts['BASIC'] if counts is not None else 'no data'}; fewer than 30 alerts per cell: too few to judge.")
    lines += ['', 'YOUR TRADES', report['trade_gap'], '', 'BULLISH AND BEARISH HEADLINES', report['news_window'], 'Attention score, display only. Not materiality, not a prediction.']
    for row in report['headlines']:
        a = row['attention']
        lines.append(f"{row['sentiment']} {row['score']} [{row['analysis_provider'] or 'provider unknown'}] · {row['timestamp']} ({row['timestamp_kind']}) · {row['source']} · {row['headline']} · {row['url']} · attention {a['score']} ({a['components_used']} of 5): {a['components']}")
    lines.append(f"Counts: {report['headline_counts']}")
    lines += ['', 'DATA HEALTH', f"Monitor running: {report['monitor_running']}; sources: {report['source_states']}",
              'Illustrative replay settings; historical close is a reference price; costs are assumed, account tariffs and fills unverified; trailing values are static distances; research reference only, not advice.',
              'Breakout and EMA20 reclaim share a checklist row; either can pass.']
    if weekly:
        lines += ['', 'PASTEABLE MONDAY DIGEST', weekly['digest']]
    text = '\n'.join(lines) + '\n'
    return subject, text, '<html><body><pre style="white-space:pre-wrap;font-family:sans-serif">' + escape(text) + '</pre></body></html>'
