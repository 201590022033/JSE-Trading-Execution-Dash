import unittest
from unittest.mock import patch
from application.daily_report.sources import read, collect


class SourceTests(unittest.TestCase):
    @patch('application.daily_report.sources.read')
    def test_unready_radar_is_never_initialized_by_report(self, read_source):
        def response(path, **kwargs):
            if path == '/health':
                return {'state': 'AVAILABLE', 'data': {}}
            if path.endswith('/radar-ready'):
                return {'state': 'AVAILABLE', 'data': {'ready': False}}
            return {'state': 'UNAVAILABLE'}
        read_source.side_effect = response
        result = collect()
        self.assertEqual(result['watches']['reason'], 'RADAR_SERVICE_NOT_READY')
        paths = [call.args[0] for call in read_source.call_args_list]
        self.assertNotIn('/api/v1/strategy-radar/watches', paths)
        self.assertNotIn('/api/v1/strategy-radar/swing', paths)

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
