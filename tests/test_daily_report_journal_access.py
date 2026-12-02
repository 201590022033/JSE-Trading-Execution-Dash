import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from unittest.mock import Mock

from flask import Flask
from application.daily_report.api import create_daily_report_blueprint
from application.daily_report.config import journal_token, scoped_journal_token_from_file
from application.opportunities.operator_api import create_operator_blueprint


class JournalAccessTests(unittest.TestCase):
    def test_scoped_token_can_only_read_journal(self):
        class Repository:
            def _job_sql(self, *args, **kwargs):
                return []
            def close(self):
                pass
        with tempfile.TemporaryDirectory() as root:
            app = Flask('scoped_journal')
            app.secret_key = 'fixture'
            app.register_blueprint(create_daily_report_blueprint(root, repository_factory=Repository))
            app.register_blueprint(create_operator_blueprint(Repository, None))
            client = app.test_client()
            journal = '/api/v1/daily-report/journal'
            with patch.dict(os.environ, {'DATABASE_URL': 'postgresql://localhost/test',
                                         'PAPER_CONTROL_TOKEN': 'operator-secret',
                                         'JSE_REPORT_JOURNAL_TOKEN': 'scoped-secret'}):
                self.assertEqual(client.get(journal).status_code, 401)
                self.assertEqual(client.get(journal, headers={'Authorization': 'Bearer wrong'}).status_code, 401)
                headers = {'Authorization': 'Bearer scoped-secret'}
                response = client.get(journal, headers=headers)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json['trades'], [])
                self.assertNotIn(b'scoped-secret', response.data)
                self.assertEqual(client.get(journal, headers=headers, environ_base={'REMOTE_ADDR': '192.0.2.5'}).status_code, 403)
                self.assertEqual(client.post('/api/paper/controls', json={}, headers=headers).status_code, 401)
                self.assertEqual(client.get(journal, headers={'Authorization': 'Bearer operator-secret'}).status_code, 200)

    def test_local_env_token_authorizes_journal_after_dashboard_restart(self):
        class Repository:
            def _job_sql(self, *args, **kwargs):
                return []
            def close(self):
                pass
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            (root / '.env.local').write_text(
                'JSE_REPORT_JOURNAL_TOKEN=local-scoped-secret\n', encoding='utf-8')
            mail_env = root / 'mail.env.local'
            mail_env.write_text('JSE_REPORT_SMTP_USER=user@example.test\n', encoding='utf-8')
            settings = root / 'runtime' / 'daily-report' / 'settings.json'
            settings.parent.mkdir(parents=True)
            settings.write_text(json.dumps({'env_file': str(mail_env)}), encoding='utf-8')
            app = Flask('local_scoped_journal')
            app.secret_key = 'fixture'
            app.register_blueprint(create_daily_report_blueprint(root, repository_factory=Repository))
            app.register_blueprint(create_operator_blueprint(Repository, None))
            client = app.test_client()
            headers = {'Authorization': 'Bearer local-scoped-secret'}
            with patch.dict(os.environ, {'DATABASE_URL': 'postgresql://localhost/test',
                                         'PAPER_CONTROL_TOKEN': 'operator-secret',
                                         'JSE_REPORT_JOURNAL_TOKEN': ''}):
                response = client.get('/api/v1/daily-report/journal', headers=headers)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json['trades'], [])
                self.assertNotIn(b'local-scoped-secret', response.data)
                self.assertEqual(client.post('/api/paper/controls', json={}, headers=headers).status_code, 401)

    def test_selected_mail_env_token_authorizes_journal_without_process_token(self):
        class Repository:
            def _job_sql(self, *args, **kwargs):
                return []
            def close(self):
                pass
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            mail_env = root / 'mail.env.local'
            mail_env.write_text('JSE_REPORT_JOURNAL_TOKEN=selected-scoped-secret\n', encoding='utf-8')
            settings = root / 'runtime' / 'daily-report' / 'settings.json'
            settings.parent.mkdir(parents=True)
            settings.write_text(json.dumps({'env_file': str(mail_env)}), encoding='utf-8')
            app = Flask('selected_scoped_journal')
            app.secret_key = 'fixture'
            app.register_blueprint(create_daily_report_blueprint(root, repository_factory=Repository))
            client = app.test_client()
            with patch.dict(os.environ, {'DATABASE_URL': 'postgresql://localhost/test',
                                         'PAPER_CONTROL_TOKEN': 'operator-secret',
                                         'JSE_REPORT_JOURNAL_TOKEN': ''}):
                response = client.get('/api/v1/daily-report/journal',
                                      headers={'Authorization': 'Bearer selected-scoped-secret'})
                self.assertEqual(response.status_code, 200)

    def test_duplicate_file_tokens_fail_closed(self):
        with tempfile.TemporaryDirectory() as root:
            env_file = Path(root, '.env.local')
            env_file.write_text(
                'JSE_REPORT_JOURNAL_TOKEN=first\nJSE_REPORT_JOURNAL_TOKEN=second\n',
                encoding='utf-8')
            self.assertIsNone(scoped_journal_token_from_file(env_file))

    def test_local_scoped_token_is_fallback_for_scheduled_job(self):
        with tempfile.TemporaryDirectory() as root:
            self.assertIsNone(journal_token({}, root))
            Path(root, '.env.local').write_text('JSE_REPORT_JOURNAL_TOKEN=local-test-token\n', encoding='utf-8')
            self.assertEqual(journal_token({}, root), 'local-test-token')
            self.assertEqual(journal_token({'JSE_REPORT_JOURNAL_TOKEN': 'chosen-token'}, root), 'chosen-token')

    def test_scheduled_report_passes_local_scoped_token_to_collector(self):
        from scripts import send_morning_report
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            (root / '.env.local').write_text('JSE_REPORT_JOURNAL_TOKEN=local-token\n', encoding='utf-8')
            mail = root / 'mail.env.local'
            mail.write_text('JSE_REPORT_SMTP_HOST=smtp.example.test\n', encoding='utf-8')
            collector = Mock(return_value={'health': {'state': 'AVAILABLE'}})
            def run(config, output, collector, notify):
                collector('2026-12-01')
                return {'state': 'SENT'}
            with patch.object(send_morning_report, 'ROOT', root), \
                 patch.object(send_morning_report, 'collect', collector), \
                 patch('application.daily_report.runner.run', side_effect=run), \
                 patch('sys.argv', ['send_morning_report.py', '--scheduled', '--env-file', str(mail)]):
                self.assertEqual(send_morning_report.main(), 0)
            collector.assert_called_once_with('2026-12-01', journal_token='local-token')


if __name__ == '__main__':
    unittest.main()
