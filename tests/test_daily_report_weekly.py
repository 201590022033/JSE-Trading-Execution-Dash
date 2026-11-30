import unittest
from datetime import date
from application.daily_report.weekly import summarize


class WeeklyTests(unittest.TestCase):
    def test_missing_snapshots_are_not_zero_and_digest_bounded(self):
        row = {'session': '2026-11-23', 'generated_at': '2026-11-24T08:00:00+02:00',
               'scorecard': [{'tier': 'FULL', 'outcome': 'RAN'}],
               'cards': [{'instrument': 'VOD', 'in_top5': True}], 'warnings': []}
        result = summarize([row], date(2026, 11, 30))
        self.assertEqual(result['tiers'], {'FULL': 1})
        self.assertEqual(len(result['missing_sessions']), 4)
        self.assertIsNone(result['stayed_all_week'])
        self.assertLessEqual(len(result['digest']), 1500)

    def test_holiday_does_not_count_as_missing(self):
        result = summarize([], date(2026, 12, 21))
        self.assertNotIn('2026-12-16', result['missing_sessions'])
        self.assertEqual(len(result['missing_sessions']), 4)


if __name__ == '__main__':
    unittest.main()
