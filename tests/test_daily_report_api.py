import tempfile
import unittest
from unittest.mock import patch
import os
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
            query.return_value.returncode = 0
            query.return_value.stdout = b'MISSING\r\n'
            response = self.client.get('/api/v1/daily-report/status', base_url='http://localhost')
        self.assertTrue(response.json['configured'])
        self.assertNotIn(b'hidden-secret', response.data)
        self.assertFalse(response.json['scheduled'])

    def test_rejects_cross_origin_and_rebinding(self):
        path = '/api/v1/daily-report/run'
        self.assertEqual(self.client.post(path, json={'action':'test'}, base_url='http://localhost', headers={'Origin':'http://evil.test'}).status_code, 403)
        self.assertEqual(self.client.post(path, json={'action':'test'}, base_url='http://evil.test', headers={'Origin':'http://evil.test'}).status_code, 403)
        self.assertEqual(self.client.get('/api/v1/daily-report/status', base_url='http://localhost', environ_overrides={'REMOTE_ADDR':'192.0.2.1'}).status_code, 403)

    def test_safe_readiness_and_cached_news_do_not_start_services(self):
        with patch.dict(os.environ, {'DATABASE_URL': ''}):
            response = self.client.get('/api/v1/daily-report/radar-ready', base_url='http://localhost')
        self.assertEqual(response.json, {'ready': False, 'repository_reads_safe': False})
        response = self.client.get('/api/v1/daily-report/news', base_url='http://localhost')
        self.assertEqual(response.json['state'], 'NOT_LOADED')
        response = self.client.get('/api/v1/daily-report/health', base_url='http://localhost')
        self.assertEqual(response.json['scope'], 'DASHBOARD_REACHABLE_DATABASE_NOT_CHECKED')

    def test_scheduling_is_locked_until_release_flag(self):
        with patch.dict(os.environ, {'JSE_REPORT_SCHEDULING_ENABLED': '0'}):
            response = self.client.post('/api/v1/daily-report/schedule', json={'enabled': True}, base_url='http://localhost')
        self.assertEqual(response.status_code, 403)

    @unittest.skipUnless(os.name == 'nt', 'Windows task control')
    def test_enabled_schedule_action_uses_fixed_local_installer(self):
        with patch.dict(os.environ, {'JSE_REPORT_SCHEDULING_ENABLED': '1'}), patch('application.daily_report.api.subprocess.run') as run:
            run.return_value.returncode = 0
            response = self.client.post('/api/v1/daily-report/schedule', json={'enabled': True}, base_url='http://localhost')
            self.assertEqual(response.status_code, 200)
            args = run.call_args.args[0]
            self.assertIn('install_morning_report_task.ps1', args[-1])
            response = self.client.post('/api/v1/daily-report/schedule', json={'enabled': False}, base_url='http://localhost')
            self.assertEqual(response.status_code, 200)
            self.assertEqual(run.call_args.args[0][-1], '-Remove')


if __name__ == '__main__':
    unittest.main()
