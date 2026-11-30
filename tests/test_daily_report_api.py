import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from flask import Flask
from application.daily_report.api import create_daily_report_blueprint


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        app = Flask(__name__)
        app.register_blueprint(create_daily_report_blueprint(self.temp.name))
        self.client = app.test_client()

    def test_config_is_local_and_does_not_return_secrets(self):
        path = Path(self.temp.name) / '.env.local'
        path.write_text('JSE_REPORT_SMTP_USER=u\nJSE_REPORT_SMTP_PASSWORD=hidden-secret\nJSE_REPORT_FROM=a@example.test\nJSE_REPORT_TO=b@example.test\n')
        response = self.client.post('/api/v1/daily-report/config', json={'env_file': str(path)}, base_url='http://localhost')
        self.assertEqual(response.status_code, 200)
        with patch('application.daily_report.api.subprocess.run') as query:
            query.return_value.returncode = 1
            response = self.client.get('/api/v1/daily-report/status', base_url='http://localhost')
        self.assertTrue(response.json['configured'])
        self.assertNotIn(b'hidden-secret', response.data)
        self.assertIsNone(response.json['scheduled'])

    def test_rejects_cross_origin_and_rebinding(self):
        path = '/api/v1/daily-report/run'
        self.assertEqual(self.client.post(path, json={'action':'test'}, base_url='http://localhost', headers={'Origin':'http://evil.test'}).status_code, 403)
        self.assertEqual(self.client.post(path, json={'action':'test'}, base_url='http://evil.test', headers={'Origin':'http://evil.test'}).status_code, 403)
        self.assertEqual(self.client.get('/api/v1/daily-report/status', base_url='http://localhost', environ_overrides={'REMOTE_ADDR':'192.0.2.1'}).status_code, 403)


if __name__ == '__main__':
    unittest.main()
