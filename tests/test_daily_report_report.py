import unittest
from datetime import datetime, timezone, date
from application.daily_report.report import build, render, trading_day


def available(data):
    return {'state': 'AVAILABLE', 'data': data}


class ReportTests(unittest.TestCase):
    def test_holidays_and_calendar_unknown(self):
        self.assertFalse(trading_day(date(2026, 12, 16)))
        self.assertFalse(trading_day(date(2026, 11, 29)))
        self.assertTrue(trading_day(date(2026, 11, 30)))
        self.assertTrue(trading_day(date(2027, 1, 4)))
        self.assertIsNone(trading_day(date(2028, 1, 3)))

    def test_unreachable_and_html_escaping(self):
        now = datetime(2026, 11, 30, 6, tzinfo=timezone.utc)
        report = build({'health': {'state': 'UNAVAILABLE'}}, now)
        self.assertEqual(report['session'], '2026-11-27')
        self.assertIn('unreachable', render(report)[1])
        data = {'health': available({'status': 'ok'}),
                'watches': available({'watches': []}),
                'news': available({'data': {'items': [{'headline': '<script>', 'sentiment': 'bullish', 'score': 1}]}})}
        report = build(data, now)
        subject, plain, html = render(report)
        self.assertIn('Monday 30 November 2026', subject)
        self.assertIn('<script>', plain)
        self.assertNotIn('<script>', html)
        self.assertIn('&lt;script&gt;', html)
        self.assertIn('No data', plain)

    def test_journal_uses_only_allowlisted_trade_fields(self):
        now = datetime(2026, 11, 30, 6, tzinfo=timezone.utc)
        sources = {'health': available({'status': 'ok'}),
                   'journal': {'state': 'AVAILABLE', 'data': [
                       {'entry': {'instrument': 'VOD', 'direction': 'LONG', 'quantity': 3,
                                  'entry_price': 100, 'opened_at': '2026-11-27T10:00:00+02:00',
                                  'notes': 'My idea 123456789', 'account_key': 'private-key',
                                  'broker_reference': 'private-reference'},
                        'closure': {'closed_at': '2026-11-27T14:00:00+02:00', 'exit_price': 105, 'net_pnl': 12},
                        'r_multiple': 1.2}]}}
        report = build(sources, now)
        _, plain, _ = render(report)
        self.assertIn('My idea [number redacted]', report['trades'][0]['reason'])
        self.assertNotIn('My idea', plain)
        self.assertNotIn('private-key', str(report))
        self.assertNotIn('private-reference', str(report))
        self.assertNotIn('costs no data', plain)

    def test_manual_journal_is_session_scoped_and_currency_costs_are_truthful(self):
        now = datetime(2026, 11, 30, 6, tzinfo=timezone.utc)
        trades = [
            {'entry': {'trade_id': 'open-close-friday', 'instrument': 'VOD', 'direction': 'LONG',
                       'quantity': 2, 'entry_price': 100, 'opened_at': '2026-11-27T10:00:00+02:00',
                       'account_currency': 'ZAR', 'notes': 'Reason'},
             'closure': {'closed_at': '2026-11-27T14:00:00+02:00', 'exit_price': 110,
                         'net_pnl': 12, 'account_currency': 'ZAR'},
             'costs_included_in_net': True, 'r_multiple': 1.2},
            {'entry': {'trade_id': 'opened-thursday', 'instrument': 'MTN', 'direction': 'LONG',
                       'quantity': 1, 'entry_price': 100, 'opened_at': '2026-11-26T10:00:00+02:00',
                       'account_currency': 'ZAR'},
             'closure': {'closed_at': '2026-11-27T11:00:00+02:00', 'exit_price': 101,
                         'net_pnl': 1, 'account_currency': 'ZAR'},
             'costs_included_in_net': True, 'r_multiple': None},
            {'entry': {'trade_id': 'old-open', 'instrument': 'AGL', 'direction': 'LONG',
                       'quantity': 1, 'entry_price': 100, 'opened_at': '2026-11-26T10:00:00+02:00',
                       'account_currency': 'ZAR'}, 'closure': None, 'r_multiple': None},
            {'entry': {'trade_id': 'unknown-time', 'instrument': 'UNKNOWN', 'direction': 'LONG',
                       'quantity': 1, 'entry_price': 100}, 'closure': None, 'r_multiple': None},
        ]
        report = build({'health': available({'status': 'ok'}),
                        'journal': {'state': 'AVAILABLE', 'data': trades}}, now)
        _, plain, _ = render(report)
        self.assertEqual([trade['instrument'] for trade in report['trades']], ['VOD', 'MTN'])
        self.assertEqual(report['trades'][0]['net_pnl'], 12)
        self.assertTrue(report['trades'][0]['costs_included_in_net'])
        self.assertNotIn('VOD', plain)
        self.assertNotIn('AGL', plain)
        self.assertNotIn('UNKNOWN ·', plain)
        self.assertTrue(any('missing or invalid session timestamps' in warning for warning in report['warnings']))
        self.assertNotIn('ZAR conversion no data', plain)

    def test_issuer_news_uses_observation_not_publication_for_window(self):
        now = datetime(2026, 11, 30, 6, tzinfo=timezone.utc)
        sources = {'health': available({'status': 'ok'}), 'issuer_news': {'VOD': available({
            'state': 'AVAILABLE', 'items': [
                {'headline': 'New report', 'observed_at': '2026-11-30T05:00:00+00:00',
                 'published_at': None, 'source_kind': 'RETAINED_SENS',
                 'source_url': 'https://example.com/news?token=private&article=4'},
                {'headline': 'Old report', 'observed_at': '2026-11-27T12:00:00+00:00',
                 'source_kind': 'RETAINED_SENS'}]})}}
        report = build(sources, now)
        self.assertEqual([i['headline'] for i in report['issuer_items']], ['New report'])
        self.assertEqual(report['issuer_items'][0]['url'], 'https://example.com/news?article=4')
        self.assertNotIn('private', str(report))

    def test_headlines_compare_with_previous_delivered_snapshot(self):
        now = datetime(2026, 11, 30, 6, tzinfo=timezone.utc)
        item = {'headline': 'VOD results', 'source': 'Example', 'url': 'https://example.com/a',
                'timestamp': '2026-11-30T05:00:00+00:00', 'timestamp_kind': 'observed; publication time unavailable',
                'sentiment': 'bullish', 'score': .8, 'analysis_provider': 'model'}
        sources = {'health': available({'status': 'ok'}), 'news': available({'data': {'items': [item]}})}
        first = build(sources, now)
        self.assertEqual(len(first['headlines']), 1)
        item['timestamp'] = '2026-11-30T05:30:00+00:00'
        second = build(sources, now, first)
        self.assertEqual(second['headlines'], [])
        self.assertIn('previous delivered snapshot', second['news_window'])

    def test_topic_sentiment_uses_scanner_aggregate_and_labels_thin_fallback(self):
        now = datetime(2026, 11, 30, 6, tzinfo=timezone.utc)
        news = {'macro': {'GOLD': {'score': -.4, 'mentions': 1}, 'OIL': {'score': 0, 'mentions': 0}},
                'items': [{'headline': 'Gold update', 'sentiment': 'neutral', 'score': 0,
                           'analysis_provider': 'keywords', 'assets': [{'name': 'GOLD'}]}]}
        report = build({'health': available({'status': 'ok'}), 'news': available({'data': news})}, now)
        plain = render(report)[1]
        self.assertEqual(report['topic_sentiment'][0]['score'], -.4)
        self.assertEqual(report['topic_sentiment'][0]['providers'], ['keywords'])
        self.assertTrue(report['topic_sentiment'][0]['thin'])
        self.assertNotIn('GOLD:', plain)
        self.assertNotIn('OIL:', plain)
        self.assertEqual(report['topic_sentiment'][0]['score'], -.4)

    def test_headline_keeps_sentiment_asset_impacts_separate_from_attention_columns(self):
        now = datetime(2026, 11, 30, 6, tzinfo=timezone.utc)
        item = {'headline': 'VOD results beat forecasts', 'source': 'Reuters South Africa',
                'url': 'https://example.com/vod', 'timestamp': '2026-11-30T05:00:00+00:00',
                'timestamp_kind': 'observed; publication time unavailable', 'sentiment': 'bullish',
                'score': .8, 'analysis_provider': 'model',
                'assets': [{'name': 'VOD', 'direction': 1, 'strength': .7},
                           {'name': 'GOLD', 'direction': -1, 'strength': .4},
                           {'name': 'BAD', 'direction': 2, 'strength': 9}]}
        report = build({'health': available({'status': 'ok'}),
                        'news': available({'data': {'items': [item]}})}, now)
        _, plain, html = render(report)
        self.assertEqual(report['headlines'][0]['sentiment_assets'], [
            {'name': 'GOLD', 'direction': -1, 'strength': .4},
            {'name': 'VOD', 'direction': 1, 'strength': .7},
        ])
        self.assertIn('VOD results beat forecasts', plain)
        self.assertIn('BULLISH', plain)
        self.assertIn('Reuters South Africa', plain)
        self.assertIn('Attention ', plain)
        self.assertNotIn('asset impacts', plain + html)
        self.assertNotIn('existing analyzer</th>', html)
        self.assertNotIn('BAD', plain + html)

    def test_partial_freshness_renders_observed_source_and_limit(self):
        now = datetime(2026, 11, 30, 6, tzinfo=timezone.utc)
        source = {'state': 'PARTIAL', 'checks': [{'source': 'radar daily', 'instrument': 'MTN',
                                                  'state': 'STALE', 'observed': '2026-11-26'}]}
        report = build({'health': available({'status': 'ok'}), 'freshness': available(source)}, now)
        plain = render(report)[1]
        self.assertTrue(any('Freshness summary covers retained report sources only' in warning
                            for warning in report['warnings']))
        self.assertIn({'source': 'radar daily', 'instrument': 'MTN', 'state': 'STALE',
                       'observed': '2026-11-26'}, report['health']['freshness_checks'])
        self.assertNotIn('Freshness · radar daily', plain)

    def test_non_five_minute_events_are_not_misclassified(self):
        now = datetime(2026, 11, 30, 6, tzinfo=timezone.utc)
        events = [{'id': 1, 'instrument': 'VOD', 'observed_at': '2026-11-27T08:00:00+00:00',
                   'trace': {'strategy_id': 'intraday_30m_research_v1', 'timeframe_minutes': 30}}]
        sources = {'health': available({'status': 'ok'}), 'monitor': available({'state': 'AVAILABLE', 'worker_running': True, 'events': events})}
        report = build(sources, now)
        self.assertEqual(report['scorecard'], [])
        self.assertTrue(any('excluded from the five-minute scorecard' in x for x in report['warnings']))

    def test_basic_alert_details_are_expandable_in_html_but_not_plain_text(self):
        now = datetime(2026, 11, 30, 6, tzinfo=timezone.utc)
        rules = [{'id': str(i), 'state': 'PASS' if i < 3 else 'FAIL', 'mandatory': i < 3} for i in range(5)]
        events = [{'id': 1, 'instrument': 'VOD', 'observed_at': '2026-11-27T08:00:00+00:00',
                   'trace': {'strategy_id': 'intraday_5m_research_v1', 'timeframe_minutes': 5, 'rules': rules}}]
        report = build({'health': available({'status': 'ok'}), 'monitor': available({'state': 'AVAILABLE', 'events': events})}, now)
        _, plain, html = render(report)
        self.assertEqual(len(report['scorecard']), 1)
        self.assertIn('Alerts fired: 1', plain)
        self.assertNotIn('ALERT SCORECARD', plain + html)
        self.assertNotIn('<summary>Show BASIC alerts</summary>', html)

    def test_paper_fills_are_labelled_and_strip_account_identifiers(self):
        now = datetime(2026, 11, 30, 6, tzinfo=timezone.utc)
        fill = {'instrument_id': 'VOD', 'direction': 'LONG', 'quantity': 5, 'fill_price': 110,
                'transaction_cost': 2, 'filled_at': '2026-11-27T09:00:00+02:00', 'account_id': 'private-id'}
        report = build({'health': available({'status':'ok'}),
                        'paper': available({'mode':'PAPER', 'recent_fills':[fill]})}, now)
        self.assertNotIn('private-id', str(report))
        self.assertNotIn('PAPER SIMULATION — NOT BROKER FILLS', render(report)[1])
        self.assertEqual(report['paper_fills'][0]['instrument_id'], 'VOD')


if __name__ == '__main__':
    unittest.main()
