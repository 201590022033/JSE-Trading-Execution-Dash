"""Build and render a gap-tolerant, research-only morning report."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from html import escape
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from .attention import select_headlines
from .scorecard import score_event
from .reference_plan import calculate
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


def _safe_note(value):
    if not isinstance(value, str):
        return ''
    return re.sub(r'(?<!\d)\d{8,}(?!\d)', '[number redacted]', value)[:2000]


def _safe_url(value):
    try:
        url = urlsplit(value)
        if url.scheme not in ('http', 'https') or not url.hostname or url.username or url.password:
            return None
        sensitive = ('token', 'secret', 'password', 'apikey', 'api_key', 'authorization', 'access_key')
        query = [(key, item) for key, item in parse_qsl(url.query, keep_blank_values=True)
                 if not any(word in key.lower() for word in sensitive)]
        return urlunsplit((url.scheme, url.netloc, url.path, urlencode(query), ''))
    except (TypeError, ValueError):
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
    names = {row.get('instrument_id'): row.get('name') for row in _data(sources, 'share_catalog').get('instruments', [])}
    watch_rows = [{**watch, 'name': names.get(watch.get('instrument'))} for watch in watch_rows]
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
        if momentum.get('session') != session:
            momentum = {}
        if pullback.get('session') != session:
            pullback = {}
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
        proposal = (sources.get('proposals') or {}).get(instrument, {}).get('data', {})
        cards.append({'instrument': instrument, 'state': watch.get('state'),
                      'rank': watch.get('rank'), 'pinned': bool(watch.get('pinned')),
                      'in_top5': bool(watch.get('in_top5')), 'session': evaluation.get('session'),
                      'passed': evaluation.get('passed'), 'applicable': evaluation.get('applicable'),
                      'failures': [r.get('id') for r in ordinary if r.get('state') == 'FAIL'],
                      'unknown_rules': [r.get('id') for r in ordinary if r.get('state') == 'UNKNOWN'],
                      'close': close,
                      'momentum': momentum.get('exhaustion_label'),
                      'momentum_quality': momentum.get('data_quality'), 'quote': quote_label,
                      'pullback': {k: pullback.get(k) for k in ('state', 'components_evaluable', 'components_total', 'score', 'data_quality')},
                      'reference_plan': calculate(proposal) if proposal and proposal.get('session') == session and proposal.get('freshness') not in ('STALE', 'UNKNOWN') else None})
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
    upcoming = [dict(title=e.get('title'), event_date=e.get('event_date'), state=e.get('state'))
                for e in _data(sources, 'calendar').get('upcoming', [])]
    issuer_items = []
    previous_close = datetime.fromisoformat(session).replace(hour=17, tzinfo=SAST)
    for instrument, source in (sources.get('issuer_news') or {}).items():
        data = source.get('data') or {}
        if source.get('state') != 'AVAILABLE' or data.get('state') in ('UNAVAILABLE', 'PARTIAL'):
            warnings.append(f'{instrument} issuer news incomplete or unavailable')
        for item in data.get('items', []):
            try:
                observed = datetime.fromisoformat(item['observed_at'].replace('Z', '+00:00'))
                if observed.utcoffset() is None or not previous_close < observed <= now:
                    continue
            except (KeyError, TypeError, ValueError):
                continue
            issuer_items.append({'instrument': instrument, 'headline': item.get('headline'),
                                 'source_kind': item.get('source_kind'), 'url': _safe_url(item.get('source_url')),
                                 'observed_at': item.get('observed_at'), 'published_at': item.get('published_at')})
    issuer_items.sort(key=lambda x: (x['source_kind'] != 'RETAINED_SENS', x['observed_at']), reverse=False)
    # Only publish a narrow allowlist: provider data can contain unrelated
    # information and report snapshots must not store credentials or accounts.
    headlines = []
    for row in news_selection['items']:
        item = row['item']
        headlines.append({'headline': item.get('headline'), 'source': item.get('source'), 'url': _safe_url(item.get('url')),
                          'timestamp': item.get('timestamp'), 'timestamp_kind': item.get('timestamp_kind'),
                          'sentiment': item.get('sentiment'), 'score': item.get('score'),
                          'analysis_provider': item.get('analysis_provider'), 'attention': row['attention']})
    journal = sources.get('journal') or {}
    trades = []
    if journal.get('state') in ('AVAILABLE', 'PARTIAL'):
        for row in journal.get('data', []):
            entry, closure = row.get('entry') or {}, row.get('closure') or {}
            if session not in (_local_date(entry.get('opened_at')), _local_date(closure.get('closed_at'))):
                continue
            trades.append({'instrument': entry.get('instrument'), 'direction': entry.get('direction'),
                           'report_trade_id': sha256(str(entry.get('trade_id')).encode()).hexdigest() if entry.get('trade_id') else None,
                           'quantity': entry.get('quantity'), 'entry_price': entry.get('entry_price'),
                           'opened_at': entry.get('opened_at'), 'exit_price': closure.get('exit_price'),
                           'closed_at': closure.get('closed_at'), 'net_pnl': closure.get('net_pnl'),
                           'r_multiple': row.get('r_multiple'), 'reason': _safe_note(entry.get('notes')),
                           'closing_note': _safe_note(closure.get('notes')), 'costs': None,
                           'source': 'USER_REPORTED_DEMO_NOT_BROKER_VERIFIED'})
    return {'schema': 'daily-report-v1', 'generated_at': now.isoformat(), 'session': session,
            'dashboard_unreachable': False, 'warnings': warnings, 'cards': cards, 'changes': changes,
            'events_today': events, 'events_upcoming': upcoming, 'issuer_items': issuer_items, 'scorecard': scored, 'headlines': headlines,
            'headline_counts': {k: v for k, v in news_selection.items() if k != 'items'},
            'news_window': 'Receipt times unavailable; retained headlines shown, reporting window unverified.',
            'monitor_running': monitor.get('worker_running'), 'monitor_available': bool(monitor),
            'monitor_endpoint_not_truncated': bool(monitor) and len(monitor.get('events', [])) < 100,
            'trades': trades if journal.get('state') in ('AVAILABLE', 'PARTIAL') else None,
            'trade_gap': 'Manual journal unavailable or only partially available.' if journal.get('state') != 'AVAILABLE' else None,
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
    sens = sum(item.get('source_kind') == 'RETAINED_SENS' for item in report.get('issuer_items', []))
    sens_label = f'at least {sens}' if sens else 'unknown'
    subject = f"JSE Dash · {report_date} (covers {session}) · {sum(counts.values()) if counts is not None else 'unknown'} alerts · Top 5 changed {turnover if turnover is not None else 'unknown'} · SENS {sens_label}"
    trade_count = len(report['trades']) if report['trades'] is not None and not report['trade_gap'] else 'no data or partial'
    lines = [subject, '', f"Alerts: {counts if counts is not None else 'no data'}; journal entries: {trade_count}; data warnings: {len(report['warnings'])}"]
    weekly = report.get('weekly')
    if weekly:
        lines += ['', 'LAST WEEK IN REVIEW',
                  f"{weekly['start']} to {weekly['end']} · {weekly['snapshots']} delivered daily snapshots · missing: {', '.join(weekly['missing_sessions']) or 'none'}",
                  f"Alerts by tier: {weekly['tiers']}; outcomes: {weekly['outcomes']}; coverage {'complete snapshots' if weekly['alert_coverage_complete'] else 'partial or unknown'}; fewer than 30 per cell: too few to judge.",
                  f"Top 5 by session: {weekly['top5_by_session']}; turnover: {weekly.get('turnover_first_to_last')}; stayed all week: {weekly['stayed_all_week'] if weekly['stayed_all_week'] is not None else 'no data'}",
                  f"Trades: {weekly['trade_summary'] if weekly['trade_summary'] is not None else 'no data or incomplete'}; SENS/news: {weekly['sens_summary'] if weekly['sens_summary'] is not None else 'no data'}; events ahead: {weekly['events_week_ahead'] if weekly['events_week_ahead'] is not None else 'no data'}.",
                  f"Data health incidents: {weekly['incidents'] if weekly['incidents'] else 'none recorded in available snapshots' if weekly['snapshots'] else 'no data'}"]
    lines += ['', 'DATA WARNINGS'] + (report['warnings'] or ['None.'])
    lines += ['', 'CHANGES SINCE PREVIOUS REPORT']
    if changes is None:
        lines.append('No previous report snapshot available.')
    elif not any(changes.values()):
        lines.append('No changes.')
    else:
        lines += [f"Entered: {', '.join(changes['entered']) or 'none'}; left: {', '.join(changes['left']) or 'none'}"] + changes['state_changes']
    lines += ['', 'TODAY AT A GLANCE'] + ([f"{e['event_date']} · {e['title']} · {e['state']}" for e in report['events_today']] or ['No events available.'])
    lines.append('Issuer SENS/news observed since the previous close (up to five retained items per share):')
    lines += [f"{item['instrument']} · {item['source_kind']} · observed {item['observed_at']} · published {item['published_at'] or 'unknown'} · {item['headline']} · {item['url']}" for item in report.get('issuer_items', [])] or ['No qualifying issuer items available.']
    lines += ['', 'WATCHED SHARES']
    for c in report['cards']:
        p = c.get('pullback') or {}
        lines.append(f"{c['instrument']} · {c['state']} · {c['passed'] if c['passed'] is not None else 'no data'}/{c['applicable'] if c['applicable'] is not None else 'no data'} · fails: {', '.join(c['failures']) or 'none recorded'} · unknown: {', '.join(c['unknown_rules']) or 'none'} · close R{c['close'] if c['close'] is not None else 'no data'} ({c['session'] or 'date unknown'}) · momentum: {c['momentum'] or 'no data'} ({c.get('momentum_quality') or 'quality unknown'}) · breakout/pullback: {p.get('state') or 'no data'}, {p.get('components_evaluable') if p.get('components_evaluable') is not None else 'no data'} of {p.get('components_total') if p.get('components_total') is not None else 5} components, research rank {p.get('score') if p.get('score') is not None else 'no data'} ({p.get('data_quality') or 'quality unknown'}) · {c['quote']}")
        if c['pinned'] or c['state'] in ('DEVELOPING', 'ENTRY_MET'):
            plan = c.get('reference_plan')
            if plan:
                lines.append(f"Conditional reference, not an instruction: entry R{plan['entry']} · stop R{plan['stop']} · target R{plan['target']} · {plan['quantity']} shares · loss at stop R{plan['loss_at_stop']} · net at target R{plan['net_at_target']} · net R:R {plan['net_reward_risk']} · costs {plan['costs_pct_stop_distance']}% of stop distance (derived). {plan['derivation']}")
            else:
                lines.append('Conditional reference plan: no data; not an instruction.')
    if not report['cards']:
        lines.append('No watch data.')
    lines += ['', 'ALERT SCORECARD', 'Hypothetical reference outcomes; no fills or costs. Ambiguous bars count as stopped.']
    for row in report['scorecard']:
        if row['tier'] in ('FULL', 'STRONG', 'UNKNOWN'):
            lines.append(f"{row['observed_at']} · {row['instrument']} · {row['tier']} · {row['outcome']} · trigger {row['trigger']} · stop {row['stop']} · target {row['target']} · best {row['best_rand']} ({row['best_r']}R) · worst {row['worst_rand']} ({row['worst_r']}R) · close versus trigger {row['close_vs_trigger']} · missing {row['missing_bars']} · rules {row['rules']}")
    lines.append(f"BASIC: {counts['BASIC'] if counts is not None else 'no data'}; fewer than 30 alerts per cell: too few to judge.")
    lines.append('Running tallies by tier, share and SAST hour: ' + (str(report['tallies']) if report.get('tallies') else 'no data'))
    lines += ['', 'YOUR TRADES', 'Demo trades below are self-reported; broker fills are unverified.']
    if report['trade_gap']:
        lines.append(report['trade_gap'])
    for trade in report['trades'] or []:
        lines.append(f"{trade['instrument']} · {trade['direction']} · qty {trade['quantity']} · entry {trade['entry_price']} ({trade['opened_at']}) · exit {trade['exit_price'] if trade['exit_price'] is not None else 'no data'} · costs no data · net R {trade['net_pnl'] if trade['net_pnl'] is not None else 'no data'} · R multiple {trade['r_multiple'] if trade['r_multiple'] is not None else 'no data'} · your reason: {trade['reason'] or 'not supplied'} · close note: {trade['closing_note'] or 'not supplied'}")
    if report['trades'] == [] and not report['trade_gap']:
        lines.append('No journal entries for this session.')
    lines += ['', 'BULLISH AND BEARISH HEADLINES', report['news_window'], 'Attention score, display only. Not materiality, not a prediction.']
    for row in report['headlines']:
        a = row['attention']
        flags = ', '.join(name for name in ('unmapped', 'unclassified') if a.get(name)) or 'classified'
        lines.append(f"{row['sentiment']} {row['score']} [{row['analysis_provider'] or 'provider unknown'}] · {row['timestamp']} ({row['timestamp_kind']}) · {row['source']} · {row['headline']} · {row['url']} · attention {a['score']} ({a['components_used']} of 5): {a['components']} · {flags}")
    lines.append(f"Counts: {report['headline_counts']}")
    lines += ['', 'DATA HEALTH', f"Monitor running: {report['monitor_running']}; sources: {report['source_states']}",
              'Illustrative replay settings; historical close is a reference price; costs are assumed, account tariffs and fills unverified; trailing values are static distances; research reference only, not advice.',
              'Conditional cash references use the dashboard scenario: R5000 price-risk budget, R100000 cap, 0.5% brokerage and 20 bps spread.',
              'Breakout and EMA20 reclaim share a checklist row; either can pass.']
    if weekly:
        lines += ['', 'PASTEABLE MONDAY DIGEST', weekly['digest']]
    text = '\n'.join(lines) + '\n'
    return subject, text, '<html><body><pre style="white-space:pre-wrap;font-family:sans-serif">' + escape(text) + '</pre></body></html>'
