import unittest
from application.daily_report.tallies import summarize


class TallyTests(unittest.TestCase):
    def test_ambiguous_counts_stopped_and_duplicate_is_not_counted(self):
        row = {'id': 1, 'instrument': 'VOD', 'observed_at': '2026-11-27T08:00:00+00:00',
               'tier': 'FULL', 'outcome': 'AMBIGUOUS', 'best_r': '2', 'worst_r': '-1'}
        result = summarize([{'scorecard': [row]}], {'scorecard': [row]})
        tally = result['share']['VOD']
        self.assertEqual(tally['count'], 1)
        self.assertEqual(tally['outcomes']['STOPPED'], 1)
        self.assertEqual(tally['ambiguous_in_stopped'], 1)
        self.assertEqual(tally['qualification'], 'too few to judge')
        self.assertEqual(result['time_of_day']['10:00']['average_best_r'], '2')

    def test_no_data_does_not_enter_averages(self):
        row = {'id': 2, 'instrument': 'MTN', 'observed_at': '2026-11-27T08:00:00+00:00',
               'tier': 'STRONG', 'outcome': 'NO DATA', 'best_r': None, 'worst_r': None}
        tally = summarize([], {'scorecard': [row]})['share']['MTN']
        self.assertEqual(tally['scored'], 0)
        self.assertIsNone(tally['average_best_r'])


if __name__ == '__main__':
    unittest.main()
