import unittest

from project_b_specs import contract_reference


class ProjectBContractReferenceTests(unittest.TestCase):
    def test_exact_alsi_and_almi_public_values_are_referenced_not_enabled(self):
        alsi = contract_reference("ALSI-DEC26.EDM")
        almi = contract_reference("ALSIMN-DEC26.EDM")

        self.assertEqual(
            alsi["contract_multiplier_zar_per_index_point"]["value"], "10",
        )
        self.assertEqual(
            almi["contract_multiplier_zar_per_index_point"]["value"], "1",
        )
        self.assertEqual(alsi["initial_margin_zar_per_contract"]["public_display_reference"], "25500")
        self.assertEqual(almi["initial_margin_zar_per_contract"]["public_display_reference"], "2550")
        for terms in (alsi, almi):
            self.assertEqual(terms["execution_use"], "DISABLED")
            self.assertEqual(terms["actual_account_sizing_use"], "DISABLED")
            self.assertIsNone(terms["tick_size_points"]["value"])
            self.assertIsNone(terms["exchange_fee_zar_per_contract_per_side"]["value"])
            self.assertIsNone(terms["clearing_fee_zar_per_contract_per_side"]["value"])
            self.assertEqual(terms["expiry_date"]["status"], "EXACT_HISTORICAL_CONTRACT_ONLY")

    def test_unknown_contract_does_not_inherit_another_contracts_terms(self):
        self.assertIsNone(contract_reference("ALSI-MAR27.EDM"))
        self.assertIsNone(contract_reference("ALSIMN-MAR27.EDM"))
        self.assertIsNone(contract_reference(None))


if __name__ == "__main__":
    unittest.main()
