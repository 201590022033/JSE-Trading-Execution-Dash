import unittest
from unittest.mock import patch
from application.daily_report.sources import read


class SourceTests(unittest.TestCase):
    def test_token_cannot_be_attached_to_arbitrary_path(self):
        with self.assertRaises(ValueError):
            read('/api/feed/news', journal_token='private')
        with self.assertRaises(ValueError):
            read('//other.example/path')

    @patch('application.daily_report.sources.build_opener')
    def test_journal_authorization_is_restricted_and_errors_are_sanitized(self, opener):
        opener.return_value.open.side_effect = OSError('private')
        response = read('/api/portfolio/accounts/' + 'a'*24 + '/trades', journal_token='private')
        self.assertEqual(response['state'], 'UNAVAILABLE')
        self.assertNotIn('private', str(response))


if __name__ == '__main__':
    unittest.main()
