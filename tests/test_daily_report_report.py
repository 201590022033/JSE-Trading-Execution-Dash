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
        self.assertIn('Monday 2026-11-30', subject)
        self.assertIn('<script>', plain)
        self.assertNotIn('<script>', html)
        self.assertIn('&lt;script&gt;', html)
        self.assertIn('no data', plain)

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
        self.assertIn('My idea [number redacted]', plain)
        self.assertNotIn('private-key', plain)
        self.assertNotIn('private-reference', str(report))
        self.assertIn('costs no data', plain)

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

    def test_non_five_minute_events_are_not_misclassified(self):
        now = datetime(2026, 11, 30, 6, tzinfo=timezone.utc)
        events = [{'id': 1, 'instrument': 'VOD', 'observed_at': '2026-11-27T08:00:00+00:00',
                   'trace': {'strategy_id': 'intraday_30m_research_v1', 'timeframe_minutes': 30}}]
        sources = {'health': available({'status': 'ok'}), 'monitor': available({'state': 'AVAILABLE', 'worker_running': True, 'events': events})}
        report = build(sources, now)
        self.assertEqual(report['scorecard'], [])
        self.assertTrue(any('excluded from the five-minute scorecard' in x for x in report['warnings']))

    def test_paper_fills_are_labelled_and_strip_account_identifiers(self):
        now = datetime(2026, 11, 30, 6, tzinfo=timezone.utc)
        fill = {'instrument_id': 'VOD', 'direction': 'LONG', 'quantity': 5, 'fill_price': 110,
                'transaction_cost': 2, 'filled_at': '2026-11-27T09:00:00+02:00', 'account_id': 'private-id'}
        report = build({'health': available({'status':'ok'}),
                        'paper': available({'mode':'PAPER', 'recent_fills':[fill]})}, now)
        self.assertNotIn('private-id', str(report))
        self.assertIn('PAPER SIMULATION — NOT BROKER FILLS', render(report)[1])
        self.assertEqual(report['paper_fills'][0]['instrument_id'], 'VOD')


if __name__ == '__main__':
    unittest.main()
