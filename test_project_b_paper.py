import unittest

from flask import Flask

from project_b_paper import paper_workspace


class ProjectBPaperTests(unittest.TestCase):
    def setUp(self):
        app = Flask(__name__)
        app.register_blueprint(paper_workspace)
        self.client = app.test_client()

    def test_page_exposes_paper_only_session_alert(self):
        response = self.client.get('/project-b/paper')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Paper session loss alert', response.data)
        self.assertIn(b'provisional brokerage', response.data)

    def test_long_paper_fill_reports_gross_and_both_provisional_fees(self):
        response = self.client.post('/project-b/paper', data={
            'side': 'long', 'quantity': '2', 'entry': '100', 'exit': '120',
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'R40.00', response.data)
        self.assertIn(b'R50.00 ex VAT', response.data)

    def test_short_paper_fill_reports_positive_gross_when_price_falls(self):
        response = self.client.post('/project-b/paper', data={
            'side': 'short', 'quantity': '2', 'entry': '120', 'exit': '100',
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'R40.00', response.data)

    def test_fractional_invalid_and_excessive_contract_inputs_are_rejected(self):
        for quantity in ('1.5', '-1', '100001', 'NaN'):
            with self.subTest(quantity=quantity):
                response = self.client.post('/project-b/paper', data={
                    'side': 'long', 'quantity': quantity, 'entry': '100', 'exit': '120',
                })
                self.assertEqual(response.status_code, 422)

    def test_unknown_side_nonfinite_or_out_of_range_prices_are_rejected(self):
        invalid_rows = (
            ('buy', '1', '100', '120'),
            ('long', '1', 'NaN', '120'),
            ('long', '1', '-1', '120'),
            ('long', '1', '100', '10000001'),
        )
        for side, quantity, entry, exit_price in invalid_rows:
            with self.subTest(side=side, entry=entry, exit=exit_price):
                response = self.client.post('/project-b/paper', data={
                    'side': side, 'quantity': quantity, 'entry': entry, 'exit': exit_price,
                })
                self.assertEqual(response.status_code, 422)


if __name__ == '__main__':
    unittest.main()
