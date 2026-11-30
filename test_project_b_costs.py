import unittest

from project_b_costs import (
    FuturesCostSchedule,
    provisional_ost_schedule,
    transition_cost,
)


class ProjectBCostTests(unittest.TestCase):
    def test_provisional_brokerage_scales_by_contract_count_and_fails_closed(self):
        schedule = provisional_ost_schedule('ALMI_DEC26')
        entry = transition_cost(schedule, 0, 3, 25000)
        exit_ = transition_cost(schedule, 3, 0, 25100)
        self.assertEqual(entry.status, 'PARTIAL')
        self.assertIsNone(entry.total)
        self.assertEqual(entry.known_subtotal, 37.5)
        self.assertEqual(exit_.known_subtotal, 37.5)
        self.assertIn('broker_vat_rate', entry.missing_components)
        self.assertIn('exchange_fee_bps', entry.missing_components)
        self.assertNotEqual(entry.known_subtotal, 0)

    def test_complete_estimate_separates_broker_fee_vat_and_market_costs(self):
        schedule = FuturesCostSchedule(
            'fixture-complete', 'ALMI_DEC26', 'ZAR', 12.5, 0.15,
            0.1, 2.0, 1.0, 1.0, 1.0, verified=True,
        )
        result = transition_cost(schedule, 0, 2, 10000)
        self.assertEqual(result.status, 'VERIFIED')
        self.assertAlmostEqual(result.total, 32.95)
        self.assertAlmostEqual(result.components['brokerage_ex_vat'], 25.0)
        self.assertAlmostEqual(result.components['broker_vat'], 3.75)
        self.assertAlmostEqual(result.components['exchange'], 0.2)
        self.assertAlmostEqual(result.components['spread'], 2.0)
        self.assertAlmostEqual(result.components['slippage'], 2.0)

    def test_fractional_contracts_and_incomplete_verified_schedule_rejected(self):
        schedule = provisional_ost_schedule('ALMI_DEC26')
        with self.assertRaises(ValueError):
            transition_cost(schedule, 0, 1.5, 25000)
        with self.assertRaises(ValueError):
            FuturesCostSchedule('bad', 'ALMI', 'ZAR', 12.5, None,
                                None, None, None, None, None, verified=True)


if __name__ == '__main__':
    unittest.main()
