import unittest
from application.daily_report.reference_plan import calculate


class ReferencePlanTests(unittest.TestCase):
    def test_dashboard_calculator_and_derived_ratios(self):
        result = calculate({'state': 'CONDITIONAL_REFERENCE', 'entry_reference': 228.17,
                            'stop_reference': 220.48, 'target_reference': 243.55})
        self.assertEqual(result['quantity'], '438')
        self.assertEqual(result['loss_at_stop'], '4959.99')
        self.assertEqual(result['net_at_target'], '5076.36')
        self.assertEqual(result['net_reward_risk'], '1.02')
        self.assertEqual(result['costs_pct_stop_distance'], '49.29')

    def test_unavailable_proposal_is_not_invented(self):
        self.assertIsNone(calculate({'state': 'UNAVAILABLE'}))


if __name__ == '__main__':
    unittest.main()
