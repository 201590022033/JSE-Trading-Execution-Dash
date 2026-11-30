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
        self.assertIsNone(trading_day(date(2027, 1, 4)))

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


if __name__ == '__main__':
    unittest.main()
