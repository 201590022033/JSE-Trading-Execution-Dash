"""Build and render a gap-tolerant, research-only morning report."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from html import escape
from math import isfinite
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from .attention import select_headlines
from .scorecard import score_event
from .reference_plan import calculate
from .calendar import trading_day, latest_expected_session

SAST = timezone(timedelta(hours=2))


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
        sensitive = ('token', 'secret', 'password', 'apikey', 'api_key', 'authorization', 'access_key', 'session', 'signature')
        query = [(key, item) for key, item in parse_qsl(url.query, keep_blank_values=True)
                 if key.lower() not in ('key', 'auth', 'code') and not any(word in key.lower() for word in sensitive)]
        return urlunsplit((url.scheme, url.netloc, url.path, urlencode(query), ''))
    except (TypeError, ValueError):
        return None


def _sentiment_assets(item):
    result = []
    for impact in item.get('assets') if isinstance(item.get('assets'), list) else []:
        if not isinstance(impact, dict):
            continue
        name = impact.get('name')
        direction, strength = impact.get('direction'), impact.get('strength')
        if not isinstance(name, str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,23}', name.strip()):
            continue
        if type(direction) is not int or direction not in (-1, 0, 1):
            continue
        if (isinstance(strength, bool) or not isinstance(strength, (int, float)) or
                not isfinite(strength) or not 0 <= strength <= 1):
            continue
        result.append({'name': name.strip().upper(), 'direction': direction,
                       'strength': round(float(strength), 2)})
    return sorted(result, key=lambda row: row['name'])


def _html_report(subject, lines, basic_details=(), headline_rows=()):
    headings = {'LAST WEEK IN REVIEW', 'DATA WARNINGS', 'CHANGES SINCE PREVIOUS REPORT',
                'TODAY AT A GLANCE', 'WATCHED SHARES', 'ALERT SCORECARD', 'YOUR TRADES',
                'PAPER SIMULATION — NOT BROKER FILLS', 'BULLISH AND BEARISH HEADLINES',
                'DATA HEALTH', 'PASTEABLE MONDAY DIGEST', 'TOPIC SENTIMENT — EXISTING ANALYZER'}
    out = ['<html><body style="font-family:Arial,sans-serif;line-height:1.5;color:#182230;max-width:800px;margin:auto">',
           '<h1 style="font-size:21px">' + escape(subject) + '</h1>']
    for line in lines[1:]:
        if not line:
            continue
        if line == '__DAILY_REPORT_HEADLINE_TABLE__':
            if not headline_rows:
                out.append('<p>No qualifying headlines.</p>')
                continue
            out.append('<table style="border-collapse:collapse;width:100%;font-size:13px"><thead><tr>'
                       '<th style="text-align:left;border-bottom:1px solid #94a3b8;padding:6px">Headline and source</th>'
                       '<th style="text-align:left;border-bottom:1px solid #94a3b8;padding:6px">SENTIMENT · existing analyzer</th>'
                       '<th style="text-align:left;border-bottom:1px solid #94a3b8;padding:6px">ATTENTION · display only</th>'
                       '</tr></thead><tbody>')
            for row in headline_rows:
                url = _safe_url(row.get('url'))
                title = escape(str(row.get('headline') or 'headline unavailable'))
                if url:
                    title = '<a href="' + escape(url, quote=True) + '">' + title + '</a>'
                metadata = ' · '.join(str(value) for value in (row.get('timestamp'), row.get('timestamp_kind'), row.get('source')) if value)
                provider = 'keyword fallback' if row.get('analysis_provider') == 'keywords' else str(row.get('analysis_provider') or 'provider unknown')
                sentiment = (escape(str(row.get('sentiment') or 'no data').upper()) + ' ' +
                             escape(str(row.get('score') if row.get('score') is not None else 'no data')) +
                             ' · ' + escape(provider))
                impacts = row.get('sentiment_assets') or []
                impact_text = '; '.join(f"{escape(asset['name'])} direction {asset['direction']:+d} strength {asset['strength']:.2f}"
                                        for asset in impacts) or 'No per-asset impacts reported'
                a = row['attention']
                components = '; '.join(f'{escape(str(key))}={escape(str(value))}' for key, value in a['components'].items())
                flags = ', '.join(row.get('flags') or []) or 'none'
                attention = (f"{escape(str(a['score']) if a['score'] is not None else 'no data')} / 100 · "
                             f"{a['components_used']} of 5 components<br>{components}<br>flags: {escape(flags)}")
                out.append('<tr><td style="vertical-align:top;border-bottom:1px solid #cbd5e1;padding:6px">' +
                           title + '<br><small>' + escape(metadata) + '</small></td><td style="vertical-align:top;border-bottom:1px solid #cbd5e1;padding:6px">' +
                           sentiment + '<br>Asset impacts: ' + impact_text + '</td><td style="vertical-align:top;border-bottom:1px solid #cbd5e1;padding:6px">' +
                           attention + '</td></tr>')
            out.append('</tbody></table>')
        elif line in headings:
            out.append('<h2 style="font-size:16px;border-bottom:1px solid #cbd5e1;padding-top:12px">' + escape(line.title()) + '</h2>')
        else:
            # Treat links as content, never as markup from an untrusted source.
            pieces, offset = [], 0
            for match in re.finditer(r'https?://[^\s<>]+', line):
                pieces.append(escape(line[offset:match.start()]))
                url = _safe_url(match.group())
                pieces.append('<a href="' + escape(url, quote=True) + '">' + escape(url) + '</a>' if url else escape(match.group()))
                offset = match.end()
            pieces.append(escape(line[offset:]))
            out.append('<p style="margin:5px 0;overflow-wrap:anywhere">' + ''.join(pieces) + '</p>')
            if line.startswith('BASIC:') and basic_details:
                out.append('<details><summary>Show BASIC alerts</summary>')
                out.extend('<p>' + escape(detail) + '</p>' for detail in basic_details)
                out.append('</details>')
    out.append('</body></html>')
    return ''.join(out)


def _news_key(item):
    # A stable digest lets the next report identify newly retained items
    # without storing the full discarded headlines.
    published = item.get('timestamp') if item.get('timestamp_kind') == 'published' else ''
    identity = '\x1f'.join(str(item.get(key) or '') for key in ('headline', 'source', 'url')) + '\x1f' + str(published or '')
    return sha256(identity.encode('utf-8')).hexdigest()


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
    freshness_detail = _data(sources, 'freshness')
    if freshness_detail.get('state') == 'PARTIAL':
        warnings.append('Freshness summary covers retained report sources only; broader dashboard coverage is unavailable.')
    from .schedule import freshness
    capture_comparison = freshness(sources, session, now)
    if capture_comparison != 'FRESH':
        warnings.insert(0, f'Daily data stale or unverified: ShareData capture/radar comparison {capture_comparison}; expected session {session}.')
    cards = []
    for watch in watch_rows:
        instrument = watch.get('instrument')
        daily = watch.get('daily') or {}
        evaluation = swing.get(instrument) or {}
        quality = evaluation.get('data_quality') or {}
        benchmark = evaluation.get('benchmark_quality') or {}
        if quality.get('provisional'):
            warnings.append(f'{instrument} daily research fields contain provisional source conflicts')
        if benchmark.get('stale') is True or benchmark.get('calendar_unverified') is True:
            warnings.append(f'{instrument} benchmark cache is stale or its calendar is unverified')
        elif not benchmark:
            warnings.append(f'{instrument} benchmark cache freshness unavailable')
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
        entry_state = evaluation.get('entry_conditions_met')
        display_state = ('ENTRY_MET' if entry_state is True else
                         'WATCHING' if entry_state is False and watch.get('state') == 'ENTRY_MET' else
                         'UNKNOWN' if entry_state is None and watch.get('state') == 'ENTRY_MET' else watch.get('state'))
        cards.append({'instrument': instrument, 'state': display_state,
                      'stored_watch_state': watch.get('state'), 'entry_conditions_met': evaluation.get('entry_conditions_met'),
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
    prior_all = {c['instrument']: c for c in previous_cards if c.get('instrument')}
    prior = {c['instrument']: c for c in previous_cards if c.get('in_top5')}
    current = {c['instrument']: c for c in cards if c.get('in_top5')}
    changes = None if previous is None else {'entered': sorted(current.keys()-prior.keys()),
               'left': sorted(prior.keys()-current.keys()),
               'state_changes': [f"{c['instrument']}: {prior_all[c['instrument']].get('state')} → {c.get('state')}"
                                 for c in cards if c['instrument'] in prior_all and c.get('state') != prior_all[c['instrument']].get('state')]}
    monitor_result = _data(sources, 'monitor')
    monitor = monitor_result if monitor_result.get('state') in ('AVAILABLE', 'PARTIAL') else {}
    if monitor_result.get('state') == 'PARTIAL':
        warnings.append(f"{monitor_result.get('invalid_event_count', 'Some')} monitor events have invalid traces and were excluded")
    if len(monitor.get('events', [])) >= 100:
        warnings.append('Monitor endpoint returned its 100-event limit; older alerts may be missing')
    if not monitor.get('worker_running'):
        warnings.append('5-minute monitor not running or status unavailable')
    scored = []
    unclassified_events = 0
    for event in monitor.get('events', []):
        if _local_date(event.get('observed_at')) != session:
            continue
        trace = event.get('trace') or {}
        if trace.get('strategy_id') != 'intraday_5m_research_v1' or trace.get('timeframe_minutes') != 5:
            unclassified_events += 1
            continue
        intraday = (sources.get('intraday') or {}).get(event.get('instrument'), {})
        bars = intraday.get('data', {}).get('bars', []) if intraday.get('state') == 'AVAILABLE' else []
        scored.append(score_event(event, bars))
    if unclassified_events:
        warnings.append(f'{unclassified_events} session monitor events have another or unverified profile and are excluded from the five-minute scorecard')
    scored.sort(key=lambda row: ({'FULL': 0, 'STRONG': 1, 'BASIC': 2}.get(row.get('tier'), 3),
                                 row.get('observed_at') or '', row.get('instrument') or ''))
    news_feed = _data(sources, 'news')
    news = news_feed.get('data') or {}
    if news_feed.get('state') in ('STALE', 'PARTIAL', 'UNAVAILABLE', 'LOADING', 'NOT_LOADED'):
        warnings.append(f"News cache is {news_feed['state'].lower()}; retained headlines may be incomplete")
    if 'keyword' in str(news.get('analysis_method') or '').lower() or any(x.get('analysis_provider') == 'keywords' for x in news.get('items', [])):
        warnings.append('News analysis includes keyword fallback; sentiment can be misleading')
    if (news.get('sources') or {}).get('NewsAPI') == 'NOT_CONFIGURED':
        warnings.append('NewsAPI is not configured')
    events = [dict(title=e.get('title'), event_date=e.get('event_date'), state=e.get('state'))
              for e in _data(sources, 'calendar').get('events', []) if e.get('event_date') == local.date().isoformat()]
    upcoming = [dict(title=e.get('title'), event_date=e.get('event_date'), state=e.get('state'))
                for e in _data(sources, 'calendar').get('upcoming', [])]
    issuer_items = []
    previous_close = datetime.fromisoformat(session).replace(hour=17, tzinfo=SAST)
    feed_items = [item for item in news.get('items', []) if isinstance(item, dict)]
    # Keep the scanner's own topic aggregates separate from display-only
    # attention scores. Zero mentions means no data, not neutral sentiment.
    topic_sentiment = []
    macro = news.get('macro') if isinstance(news.get('macro'), dict) else {}
    for name in ('ZAR', 'GOLD', 'OIL', 'PLATINUM', 'EMERGING_MARKETS'):
        item = macro.get(name)
        if not isinstance(item, dict):
            continue
        mentions, value = item.get('mentions'), item.get('score')
        if type(mentions) is not int or mentions < 0:
            continue
        if mentions and (isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value) or not -1 <= value <= 1):
            continue
        providers = sorted({str(row.get('analysis_provider') or 'unknown')[:80] for row in feed_items
                            if any(isinstance(asset, dict) and asset.get('name') == name
                                   for asset in (row.get('assets') if isinstance(row.get('assets'), list) else []))})
        topic_sentiment.append({'topic': name, 'score': value if mentions else None,
                                'mentions': mentions, 'thin': mentions == 1,
                                'providers': providers})
    news_keys = sorted({_news_key(item) for item in feed_items})
    previous_keys = set(previous['news_keys']) if previous is not None and isinstance(previous.get('news_keys'), list) else None
    newly_retained = [dict(item) for item in feed_items if previous_keys is None or _news_key(item) not in previous_keys]
    for item in newly_retained:
        if str(item.get('timestamp_kind', '')).startswith('observed') and not item.get('received_at'):
            item['received_at'] = item.get('timestamp')
    policies = _data(sources, 'source_policies').get('policies', [])
    news_selection = select_headlines(newly_retained, watch_rows, previous_close, policies=policies)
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
        try:
            numeric_score = float(item.get('score'))
            sentiment_conflict = (str(item.get('sentiment', '')).lower() == 'bullish' and numeric_score < 0) or (str(item.get('sentiment', '')).lower() == 'bearish' and numeric_score > 0)
        except (TypeError, ValueError):
            sentiment_conflict = True
        headlines.append({'headline': item.get('headline'), 'source': item.get('source'), 'url': _safe_url(item.get('url')),
                          'timestamp': item.get('timestamp'), 'timestamp_kind': item.get('timestamp_kind'),
                          'sentiment': item.get('sentiment'), 'score': item.get('score'),
                          'analysis_provider': item.get('analysis_provider'), 'sentiment_conflict': sentiment_conflict,
                          'sentiment_assets': _sentiment_assets(item),
                          'attention': row['attention']})
    journal = sources.get('journal') or {}
    paper_source = _data(sources, 'paper')
    paper_fills = []
    if paper_source.get('mode') == 'PAPER' and isinstance(paper_source.get('recent_fills'), list):
        for fill in paper_source['recent_fills']:
            if _local_date(fill.get('filled_at')) == session:
                paper_fills.append({k: fill.get(k) for k in ('instrument_id', 'direction', 'quantity', 'fill_price', 'transaction_cost', 'filled_at')})
    trades = []
    journal_unclassifiable_trades = 0
    if journal.get('state') in ('AVAILABLE', 'PARTIAL'):
        for row in journal.get('data', []):
            entry, closure = row.get('entry') or {}, row.get('closure') or {}
            opened_session = _local_date(entry.get('opened_at'))
            closed_session = _local_date(closure.get('closed_at'))
            if session not in (opened_session, closed_session):
                if opened_session is None or (row.get('closure') and closed_session is None):
                    journal_unclassifiable_trades += 1
                continue
            trades.append({'instrument': entry.get('instrument'), 'direction': entry.get('direction'),
                           'report_trade_id': sha256(str(entry.get('trade_id')).encode()).hexdigest() if entry.get('trade_id') else None,
                           'quantity': entry.get('quantity'), 'entry_price': entry.get('entry_price'),
                           'opened_at': entry.get('opened_at'), 'exit_price': closure.get('exit_price'),
                           'closed_at': closure.get('closed_at'), 'net_pnl': closure.get('net_pnl'),
                           'account_currency': entry.get('account_currency') or closure.get('account_currency'),
                           'r_multiple': row.get('r_multiple'), 'reason': _safe_note(entry.get('notes')),
                           'closing_note': _safe_note(closure.get('notes')), 'costs': None,
                           'costs_included_in_net': row.get('costs_included_in_net') is True,
                           'source': 'USER_REPORTED_DEMO_NOT_BROKER_VERIFIED'})
    if journal_unclassifiable_trades:
        warnings.append(f'{journal_unclassifiable_trades} manual journal records have missing or invalid session timestamps and were excluded.')
    capture_status = (sources.get('capture') or {}).get('data') or {}
    if capture_status.get('failed_or_unverified'):
        warnings.append(f"ShareData capture failed or could not be verified for {capture_status['failed_or_unverified']} instruments")
    collected = monitor.get('viewpoint_collection') or {}
    feed_clocks = {}
    for watch in watch_rows:
        daily_sources = (watch.get('daily') or {}).get('sources') or {}
        feed_clocks[watch['instrument']] = {name: item.get('latest_acquired_at') for name, item in daily_sources.items() if isinstance(item, dict)}
    health = {'capture_comparison': capture_comparison,
              'monitor_last_check': (monitor.get('config') or {}).get('last_check'),
              'monitor_last_status': (monitor.get('config') or {}).get('last_status'),
              'last_retained_alert': max((e.get('observed_at') for e in monitor.get('events', []) if e.get('observed_at')), default=None),
              'viewpoint_checked_at': collected.get('checked_at'), 'viewpoint_state': collected.get('state'),
              'news_last_success': news_feed.get('last_success'), 'news_state': news_feed.get('state'),
              'capture_state': capture_status.get('state') or 'UNAVAILABLE',
              'capture_finished_at': capture_status.get('finished_at'), 'capture_failures': capture_status.get('failed_or_unverified'),
              'daily_source_receipts': feed_clocks,
              'freshness_checks': freshness_detail.get('checks') or []}
    return {'schema': 'daily-report-v1', 'generated_at': now.isoformat(), 'session': session,
            'dashboard_unreachable': False, 'warnings': warnings, 'cards': cards, 'changes': changes,
            'events_today': events, 'events_upcoming': upcoming, 'issuer_items': issuer_items, 'scorecard': scored, 'headlines': headlines,
            'topic_sentiment': topic_sentiment,
            'news_available': bool(news),
            'news_keys': news_keys,
            'headline_counts': {k: v for k, v in news_selection.items() if k != 'items'},
            'news_window': ('Newly retained relative to the previous delivered snapshot; provider publication and observation clocks remain distinct.'
                            if previous_keys is not None else 'No previous delivered news snapshot; retained headlines shown, reporting window unverified.'),
            'monitor_running': monitor.get('worker_running'), 'monitor_available': bool(monitor),
            'monitor_endpoint_not_truncated': bool(monitor) and monitor.get('state') == 'AVAILABLE' and len(monitor.get('events', [])) < 100,
            'health': health,
            'paper_fills': paper_fills if paper_source.get('mode') == 'PAPER' and isinstance(paper_source.get('recent_fills'), list) else None,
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
    subject = f"JSE Dash · {report_date} (covers {session}) · {sum(counts.values()) if counts is not None else 'unknown'} retained alerts · Top 5 changed {turnover if turnover is not None else 'unknown'} · SENS {sens_label}"
    trade_count = len(report['trades']) if report['trades'] is not None and not report['trade_gap'] else 'no data or partial'
    tier_text = ', '.join(f'{k}: {v}' for k, v in counts.items()) if counts is not None else 'no data'
    lines = [subject, '', f"Alerts: {tier_text}; journal entries: {trade_count}; data warnings: {len(report['warnings'])}"]
    weekly = report.get('weekly')
    if weekly:
        weekly_turnover = weekly.get('turnover_all_week')
        turnover_text = (f"entered {', '.join(weekly_turnover['entered']) or 'none'}; left {', '.join(weekly_turnover['left']) or 'none'}"
                         + ('' if weekly_turnover['opening_transition_known'] else '; opening comparison unavailable')
                         if weekly_turnover is not None else 'no data')
        lines += ['', 'LAST WEEK IN REVIEW',
                  f"{weekly['start']} to {weekly['end']} · {weekly['snapshots']} daily report snapshots, including this report · missing: {', '.join(weekly['missing_sessions']) or 'none'}",
                  f"Alerts by tier: {weekly['tiers']}; outcomes: {weekly['outcomes']}; ambiguous included in stopped: {weekly['ambiguous_in_stopped']}; coverage {'complete snapshots' if weekly['alert_coverage_complete'] else 'partial or unknown'}; fewer than 30 per cell: too few to judge.",
                  f"Top 5 by session: {weekly['top5_by_session']}; weekly entries/exits: {turnover_text}; stayed all week: {weekly['stayed_all_week'] if weekly['stayed_all_week'] is not None else 'no data'}",
                  f"Trades: {weekly['trade_summary'] if weekly['trade_summary'] is not None else 'no data or incomplete'}.",
                  f"Data health incidents: {weekly['incidents'] if weekly['incidents'] else 'none recorded in available snapshots' if weekly['snapshots'] else 'no data'}"]
        news_week = weekly.get('sens_summary')
        if news_week:
            lines.append(f"Retained issuer SENS: at least {news_week['retained_issuer_sens_at_least']}; passing headlines: at least {news_week['passing_headlines_at_least']}, including {news_week['unmapped_passing_at_least']} unmapped.")
            for item in news_week['highest_attention']:
                lines.append(f"Attention {item['attention_score']}: {item['source']} · {item['headline']} · {item['url']}")
        else:
            lines.append('SENS/news: no data.')
        if weekly['events_week_ahead'] is None:
            lines.append('Events ahead: no data.')
        elif not weekly['events_week_ahead']:
            lines.append('Events ahead: none in the available calendar snapshot.')
        else:
            lines.append('Events ahead:')
            lines += [f"{event['event_date']} · {event['title']} · {event['state']}" for event in weekly['events_week_ahead']]
    lines += ['', 'DATA WARNINGS'] + (report['warnings'] or ['None.'])
    lines += ['', 'CHANGES SINCE PREVIOUS REPORT']
    if changes is None:
        lines.append('No previous report snapshot available.')
    elif not any(changes.values()):
        lines.append('No changes.')
    else:
        lines += [f"Entered: {', '.join(changes['entered']) or 'none'}; left: {', '.join(changes['left']) or 'none'}"] + changes['state_changes']
    highlighted = [f"{c['instrument']} {c['state']}" for c in report['cards'] if c.get('state') in ('DEVELOPING', 'ENTRY_MET')]
    if highlighted:
        lines.append('Currently developing or entry met: ' + ', '.join(highlighted))
    lines += ['', 'TODAY AT A GLANCE'] + ([f"{e['event_date']} · {e['title']} · {e['state']}" for e in report['events_today']] or ['No events available.'])
    lines.append('Issuer SENS/news observed since the previous close (up to five retained items per share):')
    lines += [f"{item['instrument']} · {item['source_kind']} · observed {item['observed_at']} · published {item['published_at'] or 'unknown'} · {item['headline']} · {item['url']}" for item in report.get('issuer_items', [])] or ['No qualifying issuer items available.']
    lines += ['', 'WATCHED SHARES']
    for c in report['cards']:
        p = c.get('pullback') or {}
        lines.append(f"{c['instrument']} · {c['state'] or 'UNKNOWN'} · {c['passed'] if c['passed'] is not None else 'no data'}/{c['applicable'] if c['applicable'] is not None else 'no data'} · fails: {', '.join(c['failures']) or 'none recorded'} · unknown: {', '.join(c['unknown_rules']) or 'none'} · close {'R'+str(c['close']) if c['close'] is not None else 'no data'} ({c['session'] or 'date unknown'}) · momentum: {c['momentum'] or 'no data'} ({c.get('momentum_quality') or 'quality unknown'}) · breakout/pullback: {p.get('state') or 'no data'}, {p.get('components_evaluable') if p.get('components_evaluable') is not None else 'no data'} of {p.get('components_total') if p.get('components_total') is not None else 5} components, research rank {p.get('score') if p.get('score') is not None else 'no data'} ({p.get('data_quality') or 'quality unknown'}) · {c['quote']}")
        if c.get('entry_conditions_met') is None:
            lines.append('Daily entry conditions: unverified.')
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
            def val(key):
                return row.get(key) if row.get(key) is not None else 'no data'
            kind = ' · TIER UPGRADE' if row.get('event_kind') == 'TIER_UPGRADE' else ''
            lines.append(f"{row['observed_at']} · {row['instrument']} · {row['tier']}{kind} · {row['outcome']} · trigger {val('trigger')} · stop {val('stop')} · target {val('target')} · best {val('best_rand')} rand per share ({val('best_r')} R) · worst {val('worst_rand')} rand per share ({val('worst_r')} R) · close versus trigger {val('close_vs_trigger')} rand per share · missing {val('missing_bars')} · rules {row['rules']}")
    lines.append(f"BASIC: {counts['BASIC'] if counts is not None else 'no data'}; fewer than 30 alerts per cell: too few to judge.")
    lines.append('Running tallies by tier, share and SAST hour (retained report snapshots only):')
    for group, values in (report.get('tallies') or {}).items():
        for label, tally in values.items():
            outcomes = ', '.join(f'{name}: {count}' for name, count in tally['outcomes'].items())
            lines.append(f"{group} {label}: {tally['count']} alerts; {outcomes}; ambiguous included in stopped: {tally['ambiguous_in_stopped']}; average best {tally['average_best_rand'] or 'no data'} rand/share ({tally['average_best_r'] or 'no data'}R), worst {tally['average_worst_rand'] or 'no data'} rand/share ({tally['average_worst_r'] or 'no data'}R) · {tally['qualification']}")
    if not report.get('tallies') or not any(report['tallies'].values()):
        lines.append('No scored alert history retained in report snapshots.')
    lines += ['', 'YOUR TRADES', 'Demo trades below are self-reported; broker fills are unverified.']
    if report['trade_gap']:
        lines.append(report['trade_gap'])
    def reported_result(trade):
        amount, currency = trade.get('net_pnl'), trade.get('account_currency')
        if amount is None:
            return 'no data'
        currency = str(currency).upper() if currency else None
        if currency == 'ZAR':
            return f'R{amount} (ZAR)'
        if currency:
            return f'{currency} {amount}; ZAR conversion no data'
        return f'{amount} (currency unknown; ZAR conversion no data)'
    for trade in report['trades'] or []:
        costs = ('included in the owner-reported net; itemized amount no data'
                 if trade.get('costs_included_in_net') else 'no data')
        lines.append(f"{trade['instrument']} · {trade['direction']} · qty {trade['quantity']} · entry {trade['entry_price']} ({trade['opened_at']}) · exit {trade['exit_price'] if trade['exit_price'] is not None else 'no data'} · costs {costs} · net result {reported_result(trade)} · R multiple {trade['r_multiple'] if trade['r_multiple'] is not None else 'no data'} · your reason: {trade['reason'] or 'not supplied'} · close note: {trade['closing_note'] or 'not supplied'}")
    if report['trades'] == [] and not report['trade_gap']:
        lines.append('No manual journal trades were opened or closed in this session.')
    lines += ['', 'PAPER SIMULATION — NOT BROKER FILLS']
    if report.get('paper_fills') is None:
        lines.append('Paper fills: no data.')
    elif not report['paper_fills']:
        lines.append('No fills for the session in the latest 20 retained paper fills; older history is not checked.')
    else:
        lines += [f"{item['filled_at']} · {item['instrument_id']} · {item['direction']} · quantity {item['quantity']} · simulated price {item['fill_price']} · simulated cost {item['transaction_cost']}" for item in report['paper_fills']]
        lines.append('This is limited to the latest 20 retained paper fills.')
    lines += ['', 'BULLISH AND BEARISH HEADLINES', report['news_window'],
              'Sentiment is the existing analyzer output. Attention is a separate display-only reading order, not materiality or a prediction.',
              'Authority tier scores are editable display assumptions; unknown components are omitted and the remainder renormalised.']
    if any(row.get('analysis_provider') == 'keywords' for row in report['headlines']):
        lines.append('Keyword fallback can score one-sided words +1 or -1 even when the headline is misleading.')
    headline_rows = []
    for row in report['headlines']:
        a = row['attention']
        flags = [name for name in ('unmapped', 'unclassified') if a.get(name)]
        if row.get('sentiment_conflict'):
            flags.append('sentiment label/score conflict')
        headline_rows.append({**row, 'flags': flags})
    lines.append('__DAILY_REPORT_HEADLINE_TABLE__')
    news_counts = report['headline_counts']
    if report.get('news_available'):
        lines.append(f"{news_counts['not_shown']} neutral or below threshold not shown, including {news_counts['not_shown_watched']} naming a watched share; {news_counts['more_passing']} more passing; {news_counts['model_excluded']} excluded by model-only setting; {news_counts['below_display_floor']} below attention display floor.")
    else:
        lines.append('Headline counts: no data.')
    lines += ['', 'TOPIC SENTIMENT — EXISTING ANALYZER']
    topics = report.get('topic_sentiment') or []
    if not topics:
        lines.append('No topic sentiment data available.')
    for topic in topics:
        providers = ', '.join('keyword fallback' if p == 'keywords' else p for p in topic['providers']) or 'unknown'
        score = topic['score'] if topic['score'] is not None else 'no data'
        mention_label = 'mention' if topic['mentions'] == 1 else 'mentions'
        lines.append(f"{topic['topic']}: {score} · {topic['mentions']} {mention_label} · provider {providers}" + (' · thin: one mention' if topic['thin'] else ''))
    health = report.get('health') or {}
    lines += ['', 'DATA HEALTH', f"Monitor running: {report['monitor_running']}; last check: {health.get('monitor_last_check') or 'no data'}; last state: {health.get('monitor_last_status') or 'no data'}; last retained alert: {health.get('last_retained_alert') or 'no data'}",
              f"ShareData refresh: {health.get('capture_state') or 'no data'} at {health.get('capture_finished_at') or 'unknown'}, failed/unverified: {health.get('capture_failures') if health.get('capture_failures') is not None else 'no data'}; ViewPoint collection: {health.get('viewpoint_state') or 'no data'} checked {health.get('viewpoint_checked_at') or 'unknown'}; news: {health.get('news_state') or 'no data'} last success {health.get('news_last_success') or 'unknown'}",
              'Daily-source receipt times by share:',
              'Illustrative replay settings; historical close is a reference price; costs are assumed, account tariffs and fills unverified; trailing values are static distances; research reference only, not advice.',
              'Conditional cash references use the dashboard scenario: R5000 price-risk budget, R100000 cap, 0.5% brokerage and 20 bps spread.',
              'Breakout and EMA20 reclaim share a checklist row; either can pass.',
              'Open the dashboard: http://localhost:5000/']
    for check in health.get('freshness_checks', []):
        lines.append(f"Freshness · {check.get('source') or 'unknown source'}{(' · ' + str(check['instrument'])) if check.get('instrument') else ''}: {check.get('state') or 'UNKNOWN'} at {check.get('observed') or 'unknown'}")
    if datetime.fromisoformat(report['generated_at']).astimezone(SAST).year == 2027:
        lines.append('2027 report calendar: South African public holidays and independent JSE market listings; exceptional closures may change.')
    # Keep provider clocks separate rather than implying any one receipt is
    # the publication time or a live quote.
    clocks = health.get('daily_source_receipts') or {}
    if clocks:
        insert_at = lines.index('Daily-source receipt times by share:') + 1
        for instrument, values in sorted(clocks.items()):
            lines.insert(insert_at, instrument + ': ' + ', '.join(f'{name} {stamp or "no data"}' for name, stamp in sorted(values.items())))
            insert_at += 1
    else:
        lines.insert(lines.index('Daily-source receipt times by share:') + 1, 'No data.')
    if weekly:
        lines += ['', 'PASTEABLE MONDAY DIGEST', weekly['digest']]
    plain_lines = []
    for line in lines:
        if line == '__DAILY_REPORT_HEADLINE_TABLE__':
            if not headline_rows:
                plain_lines.append('No qualifying bullish or bearish headlines.')
            for row in headline_rows:
                a = row['attention']
                provider = 'keyword fallback' if row.get('analysis_provider') == 'keywords' else row.get('analysis_provider') or 'provider unknown'
                impacts = '; '.join(f"{item['name']} direction {item['direction']:+d} strength {item['strength']:.2f}"
                                    for item in row.get('sentiment_assets') or []) or 'none reported'
                flags = ', '.join(row.get('flags') or []) or 'none'
                plain_lines.extend([
                    f"Headline: {row.get('headline') or 'headline unavailable'} · {row.get('timestamp') or 'time no data'} ({row.get('timestamp_kind') or 'time kind unknown'}) · {row.get('source') or 'source no data'} · {row.get('url') or 'no link'}",
                    f"SENTIMENT — {str(row.get('sentiment') or 'no data').upper()} {row.get('score') if row.get('score') is not None else 'no data'} [{provider}] · asset impacts: {impacts}",
                    f"ATTENTION — {a['score'] if a['score'] is not None else 'no data'} / 100 ({a['components_used']} of 5 components): {a['components']} · flags: {flags}",
                ])
        else:
            plain_lines.append(line)
    text = '\n'.join(plain_lines) + '\n'
    basic_details = [f"{row.get('observed_at') or 'unknown time'} · {row.get('instrument') or 'unknown share'} · "
                     f"{'TIER UPGRADE · ' if row.get('event_kind') == 'TIER_UPGRADE' else ''}"
                     f"{row.get('outcome') or 'NO DATA'} · rules {row.get('rules') or 'no data'}"
                     for row in report['scorecard'] if row.get('tier') == 'BASIC']
    return subject, text, _html_report(subject, lines, basic_details, headline_rows)
