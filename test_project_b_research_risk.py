import unittest

from project_b_research_risk import calculate_research_position_size


def _scenario(**overrides):
    values = {
        "contract_id": "ALSI-RESEARCH-DEC26",
        "expiry_date": "2026-12-17",
        "assumption_label": "unverified test scenario",
        "currency": "ZAR",
        "capital_zar": "10000",
        "risk_percent": "1",
        "point_value_zar_per_point": "10",
        "tick_size_points": "0.25",
        "margin_zar_per_contract": "1000",
        "stop_distance_points": "1.1",
        "round_trip_cost_zar_per_contract": "2",
        "slippage_ticks": "1",
        "daily_risk_limit_zar": "250",
        "daily_risk_used_zar": "0",
    }
    values.update(overrides)
    return values


class ProjectBResearchRiskTests(unittest.TestCase):
    def test_rounds_stop_up_and_applies_position_daily_and_margin_caps(self):
        result = calculate_research_position_size(_scenario())
        self.assertEqual(result["status"], "CALCULATED_RESEARCH_SCENARIO")
        self.assertEqual(result["whole_contract_count"], 5)
        self.assertEqual(result["tick_rounded_stop_distance_points"], "1.25")
        self.assertEqual(result["risk_per_contract_zar"], "17.00")
        self.assertEqual(result["planned_risk_zar"], "85.00")
        self.assertEqual(result["margin_used_zar"], "5000")
        self.assertFalse(result["broker_terms_verified"])
        self.assertEqual(
            result["contract"]["terms_status"],
            "USER_SUPPLIED_UNVERIFIED_RESEARCH_ASSUMPTION",
        )

    def test_daily_risk_limit_blocks_new_scenario_size(self):
        result = calculate_research_position_size(
            _scenario(daily_risk_used_zar="250")
        )
        self.assertEqual(result["status"], "BLOCKED_RESEARCH_SCENARIO")
        self.assertEqual(result["whole_contract_count"], 0)
        self.assertEqual(result["binding_limits"], ["remaining_daily_risk"])
        self.assertEqual(result["daily_risk_remaining_after_zar"], "0.00")

    def test_missing_tick_and_contract_assumptions_never_get_defaulted(self):
        scenario = _scenario()
        scenario["tick_size_points"] = ""
        scenario["contract_id"] = ""
        result = calculate_research_position_size(scenario)
        self.assertEqual(result["status"], "UNAVAILABLE")
        self.assertIn("tick_size_points", result["missing_inputs"])
        self.assertIn("contract_id", result["missing_inputs"])

    def test_rejects_fractional_slippage_and_invalid_expiry(self):
        for scenario in (
            _scenario(slippage_ticks="0.5"),
            _scenario(expiry_date="17-12-2026"),
            _scenario(capital_zar="1e999999999"),
        ):
            with self.subTest(scenario=scenario):
                with self.assertRaises(ValueError):
                    calculate_research_position_size(scenario)


if __name__ == "__main__":
    unittest.main()
