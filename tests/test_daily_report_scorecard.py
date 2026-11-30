import unittest

from application.daily_report.scorecard import score_event, tier


def bar(minute, high, low, close=100):
    def f(n): return {'state': 'AVAILABLE', 'selected': {'value': str(n)}}
    return {'interval_minutes': 5, 'provisional': False,
            'bar_start': f'2026-11-27T08:{minute:02d}:00+00:00',
            'bar_end': f'2026-11-27T08:{minute+5:02d}:00+00:00',
            'fields': {'high': f(high), 'low': f(low), 'close': f(close)}}


def event():
    return {'id': 1, 'instrument': 'VOD', 'observed_at': '2026-11-27T08:01:00+00:00',
            'trace': {'component_plan': {'reference_close': '100', 'stop_price': '98', 'target_price': '104'},
                      'rules': [{'mandatory': i < 3, 'state': 'PASS'} for i in range(5)]}}


class ScorecardTests(unittest.TestCase):
    def test_outcomes_and_ambiguous_order(self):
        rows = [bar(5, 101, 99), bar(10, 105, 99), bar(15, 101, 99)]
        self.assertEqual(score_event(event(), rows)['outcome'], 'RAN')
        rows[0] = bar(5, 101, 97)
        self.assertEqual(score_event(event(), rows)['outcome'], 'STOPPED')
        rows[0] = bar(5, 105, 97)
        self.assertEqual(score_event(event(), rows)['outcome'], 'AMBIGUOUS')
        self.assertEqual(score_event(event(), [bar(5, 101, 99), bar(10, 101, 99), bar(15, 101, 99)])['outcome'], 'FIZZLED')

    def test_gap_prevents_fabricated_result(self):
        result = score_event(event(), [bar(5, 101, 99), bar(15, 105, 99)])
        self.assertEqual(result['outcome'], 'NO DATA')
        self.assertEqual(result['missing_bars'], 1)
        self.assertIsNone(result['best_r'])

    def test_hit_before_gap_keeps_outcome_but_not_full_excursion(self):
        result = score_event(event(), [bar(5, 105, 99), bar(15, 101, 99)])
        self.assertEqual(result['outcome'], 'RAN')
        self.assertEqual(result['missing_bars'], 1)
        self.assertEqual(result['reason'], 'POST_OUTCOME_GAP')
        self.assertIsNone(result['best_r'])

    def test_tiers_and_unqualified_trace(self):
        trace = event()['trace']
        self.assertEqual(tier(trace), 'FULL')
        trace['rules'][4]['state'] = 'FAIL'
        self.assertEqual(tier(trace), 'STRONG')
        trace['rules'][3]['state'] = 'FAIL'
        self.assertEqual(tier(trace), 'BASIC')
        trace['rules'][0]['state'] = 'UNKNOWN'
        self.assertEqual(tier(trace), 'UNKNOWN')


if __name__ == '__main__':
    unittest.main()
