import tempfile
import unittest
from threading import Event
from unittest.mock import patch
import os
from pathlib import Path
from flask import Flask
from application.daily_report.api import create_daily_report_blueprint, _schedule_shell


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

    def test_system_test_uses_scoped_root_token_when_mail_file_omits_it(self):
        mail_env = Path(self.temp.name) / 'mail.env'
        mail_env.write_text(
            'JSE_REPORT_SMTP_HOST=smtp.example.test\n'
            'JSE_REPORT_SMTP_PORT=465\n'
            'JSE_REPORT_SMTP_USER=user@example.test\n'
            'JSE_REPORT_SMTP_PASSWORD=test-password\n'
            'JSE_REPORT_FROM=user@example.test\n'
            'JSE_REPORT_TO=user@example.test\n', encoding='utf-8')
        (Path(self.temp.name) / '.env.local').write_text(
            'JSE_REPORT_JOURNAL_TOKEN=scoped-read-only-token\n', encoding='utf-8')
        configured = self.client.post('/api/v1/daily-report/config', json={'env_file': str(mail_env)},
                                      base_url='http://localhost')
        self.assertEqual(configured.status_code, 200)

        delivered = Event()
        def fake_prepare(folder, *, journal_token=None, test=False):
            self.assertEqual(journal_token, 'scoped-read-only-token')
            self.assertTrue(test)
            return {'plain': 'TEST EMAIL', 'subject': '[TEST] Report', 'html': '<p>TEST EMAIL</p>'}
        def fake_deliver(*args):
            delivered.set()

        with patch('application.daily_report.api.prepare', side_effect=fake_prepare), \
                patch('application.daily_report.api.deliver', side_effect=fake_deliver):
            response = self.client.post('/api/v1/daily-report/run', json={'action': 'test'},
                                        base_url='http://localhost')
            self.assertEqual(response.status_code, 202)
            self.assertTrue(delivered.wait(3), 'System tab test delivery did not complete')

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

    def test_retained_journal_requires_auth_and_strips_account_data(self):
        class Repository:
            def _job_sql(self, *args, **kwargs):
                return [('manual-demo-journal:' + 'a' * 24,)]
            def close(self):
                pass
        app = Flask('journal_test')
        app.register_blueprint(create_daily_report_blueprint(self.temp.name, repository_factory=Repository))
        client = app.test_client()
        path = '/api/v1/daily-report/journal'
        with patch.dict(os.environ, {'DATABASE_URL': 'postgresql://localhost/test', 'PAPER_CONTROL_TOKEN': 'secret'}):
            self.assertEqual(client.get(path, base_url='http://localhost').status_code, 401)
            with patch('manual_demo_journal.ManualDemoJournal.review', return_value={'trades': [
                {'entry': {'instrument': 'MTN', 'account_key': 'sensitive', 'broker_reference': 'private'},
                 'closure': None, 'r_multiple': None}]}):
                response = client.get(path, base_url='http://localhost', headers={'Authorization': 'Bearer secret'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json['state'], 'AVAILABLE')
        self.assertNotIn(b'sensitive', response.data)
        self.assertNotIn(b'private', response.data)

    def test_retained_journal_uses_stored_entries_without_broker_calls(self):
        from datetime import datetime, timezone
        from hashlib import sha256
        from manual_demo_journal import ManualDemoJournal
        from persistence.sqlite_repository import SQLiteRepository
        path = Path(self.temp.name) / 'fixture.sqlite3'
        store = SQLiteRepository(path)
        account = {'key': 'a' * 24, 'environment': 'DEMO', 'state': 'AVAILABLE', 'account_currency': 'ZAR'}
        journal = ManualDemoJournal(store, clock=lambda: datetime(2026, 11, 30, 8, tzinfo=timezone.utc))
        journal.open(account, {
            'trade_id': '00000000-0000-0000-0000-000000000001', 'instrument': 'MTN', 'direction': 'LONG',
            'quantity': 2, 'entry_price': 100, 'opened_at': '2026-11-30T07:00:00+00:00',
            'idea_source': 'MY_IDEA', 'notes': 'My own reason'})
        journal.close('a' * 24, '00000000-0000-0000-0000-000000000001', {
            'closed_at': '2026-11-30T07:30:00+00:00', 'exit_price': 110, 'net_pnl': 18, 'notes': 'Closed'})
        store.close()
        before = sha256(path.read_bytes()).hexdigest()
        # Reuse the already-initialized fixture; this exercises the real journal
        # reader while keeping the test independent of the operational database.
        store = SQLiteRepository(path)
        app = Flask('real_journal_test')
        app.register_blueprint(create_daily_report_blueprint(self.temp.name, repository_factory=lambda: store))
        with patch.dict(os.environ, {'DATABASE_URL': 'postgresql://localhost/test', 'PAPER_CONTROL_TOKEN': 'secret'}), \
                patch('connected_accounts.connected_snapshot', side_effect=AssertionError('must not contact broker')):
            response = app.test_client().get('/api/v1/daily-report/journal', base_url='http://localhost',
                                             headers={'Authorization': 'Bearer secret'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json['trades'][0]['entry']['notes'], 'My own reason')
        self.assertEqual(response.json['trades'][0]['entry']['account_currency'], 'ZAR')
        self.assertEqual(response.json['trades'][0]['closure']['account_currency'], 'ZAR')
        self.assertTrue(response.json['trades'][0]['costs_included_in_net'])
        self.assertEqual(before, sha256(path.read_bytes()).hexdigest())

    def test_source_policy_endpoint_reads_without_seeding(self):
        class Repository:
            def _job_sql(self, query, *args, **kwargs):
                self.query = query
                return [('moneyweb_rss', 'Moneyweb', 3, 1.0)]
            def close(self):
                pass
        repo = Repository()
        app = Flask('policy_test')
        app.register_blueprint(create_daily_report_blueprint(self.temp.name, repository_factory=lambda: repo))
        with patch.dict(os.environ, {'DATABASE_URL': 'postgresql://localhost/test'}):
            response = app.test_client().get('/api/v1/daily-report/source-policies', base_url='http://localhost')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(repo.query.startswith('SELECT '))
        self.assertEqual(response.json['policies'][0]['authority_tier'], 3)

    def test_source_policy_read_leaves_fixture_database_unchanged(self):
        from hashlib import sha256
        from persistence.sqlite_repository import SQLiteRepository
        path = Path(self.temp.name) / 'policies.sqlite3'
        repo = SQLiteRepository(path)
        self.addCleanup(repo.close)
        repo.store._connection.execute(
            "INSERT INTO source_policies (source_id,source_name,source_class,authority_tier,access_mode,status,weight,created_at,updated_at) VALUES (?,?,?,?,?,?,?,?,?)",
            ('fixture', 'Fixture Source', 'financial_media', 3, 'manual', 'test', 1.0, '2026-11-30', '2026-11-30'))
        repo.store._connection.commit()
        before = sha256(path.read_bytes()).hexdigest()
        app = Flask('real_policy_test')
        app.register_blueprint(create_daily_report_blueprint(self.temp.name, repository_factory=lambda: repo))
        with patch.dict(os.environ, {'DATABASE_URL': 'postgresql://localhost/test'}):
            response = app.test_client().get('/api/v1/daily-report/source-policies', base_url='http://localhost')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json['policies'][0]['source_name'], 'Fixture Source')
        self.assertEqual(before, sha256(path.read_bytes()).hexdigest())

    def test_scheduling_is_locked_until_release_flag(self):
        with patch.dict(os.environ, {'JSE_REPORT_SCHEDULING_ENABLED': '0'}):
            response = self.client.post('/api/v1/daily-report/schedule', json={'enabled': True}, base_url='http://localhost')
        self.assertEqual(response.status_code, 403)

    def test_scheduler_prefers_available_powershell_seven(self):
        with patch('application.daily_report.api.shutil.which', return_value='C:/PowerShell/pwsh.exe'):
            self.assertEqual(_schedule_shell(), 'C:/PowerShell/pwsh.exe')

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
