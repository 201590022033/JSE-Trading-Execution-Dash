import unittest

from project_b_costs import (
    FuturesCostSchedule,
    provisional_ost_schedule,
    public_ost_reference_schedule,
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
        self.assertIn('exchange_fee', entry.missing_components)
        self.assertIsNone(schedule.broker_vat_rate)
        self.assertEqual(schedule.tick_size, None)
        self.assertIsNone(schedule.contract_multiplier)
        self.assertFalse(schedule.verified)

    def test_public_reference_cost_schedule_shows_vat_but_keeps_all_in_total_unavailable(self):
        schedule = public_ost_reference_schedule('ALSIMN-DEC26.EDM')
        entry = transition_cost(schedule, 0, 3, 25000)
        exit_ = transition_cost(schedule, 3, 0, 25100)
        self.assertAlmostEqual(entry.known_subtotal, 43.125)
        self.assertAlmostEqual(exit_.known_subtotal, 43.125)
        self.assertAlmostEqual(entry.components['broker_vat'], 5.625)
        self.assertIn('clearing_fee_per_contract', entry.missing_components)
        self.assertIn('other_levy_per_contract', entry.missing_components)
        self.assertEqual(schedule.contract_multiplier, 1)
        self.assertIsNone(schedule.tick_size)
        self.assertFalse(schedule.verified)

    def test_complete_estimate_separates_broker_fee_vat_and_market_costs(self):
        schedule = FuturesCostSchedule(
            'fixture-complete', 'ALMI_DEC26', 'ZAR', 12.5, 0.15,
            0.1, 2.0, 1.0, 1.0, 1.0, verified=True,
            clearing_fee_per_contract=0,
            other_levy_per_contract=0,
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
