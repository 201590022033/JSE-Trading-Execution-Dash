import os
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest

from application.strategy_radar import viewpoint_supervisor


class ViewPointSupervisorStatusTests(unittest.TestCase):
    def test_setup_helper_does_not_create_a_windows_console(self):
        flags = viewpoint_supervisor._setup_creation_flags()
        if os.name == 'nt':
            self.assertEqual(flags, subprocess.CREATE_NO_WINDOW)
        else:
            self.assertEqual(flags, 0)

    def test_daily_attempt_limit_is_reported_as_task_failure(self):
        self.assertEqual(
            viewpoint_supervisor.supervisor_exit_code(
                {'state': 'DAILY_ATTEMPT_LIMIT'}),
            2)

    def test_blocked_broker_state_is_reported_as_task_failure(self):
        self.assertEqual(
            viewpoint_supervisor.supervisor_exit_code(
                {'state': 'BROKER_SESSION_UNCERTAIN'}),
            2)

    def test_expected_idle_states_remain_successful_task_runs(self):
        for state in ('OWNER_RUNNING', 'START_PENDING', 'RESTART_COOLDOWN',
                      'CLEAN_EXIT_NO_RESTART'):
            with self.subTest(state=state):
                self.assertEqual(
                    viewpoint_supervisor.supervisor_exit_code({'state': state}),
                    0)

    def test_missing_result_is_not_treated_as_failure(self):
        self.assertEqual(viewpoint_supervisor.supervisor_exit_code({}), 0)


class EdgeProcessProbeTests(unittest.TestCase):
    def run_probe(self, stdout, returncode=0):
        completed = subprocess.CompletedProcess(
            args=['powershell.exe'], returncode=returncode,
            stdout=stdout, stderr='')
        with (
            patch.object(viewpoint_supervisor.os, 'name', 'nt'),
            patch.object(viewpoint_supervisor.shutil, 'which', return_value='powershell.exe'),
            patch.object(viewpoint_supervisor.subprocess, 'run', return_value=completed) as run,
        ):
            state = viewpoint_supervisor._browser_process_state_for_profile(
                'collector-profile')
        return state, run

    def test_probe_accepts_only_compact_classification_output(self):
        for expected in ('DEDICATED_PROFILE_IN_USE', 'BROKER_SESSION_UNCERTAIN',
                         'UNRELATED_EDGE_PRESENT', 'NONE'):
            with self.subTest(expected=expected):
                state, run = self.run_probe(expected + '\r\n')
                self.assertEqual(state, expected)
                self.assertNotIn('ConvertTo-Json', run.call_args.args[0][-1])
                self.assertIn(
                    'JSE_VIEWPOINT_EDGE_PROFILE_PATH', run.call_args.kwargs['env'])

    def test_probe_fails_closed_on_unexpected_process_output(self):
        with self.assertRaisesRegex(ValueError, 'invalid state'):
            self.run_probe('process_id,command_line,window_title')

    def test_probe_failure_remains_closed(self):
        with self.assertRaisesRegex(RuntimeError, 'EDGE_PROCESS_PROBE_FAILED'):
            self.run_probe('', returncode=1)


class FailedCollectorRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.folder = self.root / 'runtime' / 'local-swing-data' / 'strategy-radar'
        self.folder.mkdir(parents=True)
        (self.folder / 'viewpoint-edge-profile').mkdir()
        (self.folder / 'viewpoint-requests').mkdir()
        self.now = datetime(2026, 12, 10, 10, 30, tzinfo=timezone.utc)
        self.state_path = self.folder / 'viewpoint-supervisor-state.json'
        self.lifecycle_path = self.folder / 'viewpoint-collector-lifecycle.json'
        self.write_json(self.state_path, {
            'schema': 'viewpoint-supervisor-state-v1',
            'date_sast': '2026-12-10',
            'attempts': 2,
            'last_start_at_utc': '2026-12-10T08:00:00+00:00',
        })
        self.write_json(self.lifecycle_path, {
            'state': 'EXITED',
            'exit_code': 1,
            'exit_reason': 'COLLECTOR_ERROR',
            'error_type': 'TargetClosedError',
            'process_id': 6160,
            'broker_authentication_state': 'UNVERIFIED',
        })
        self.owner_probe = lambda _path: 'FREE'
        self.browser_probe = lambda _path: 'NONE'

    def tearDown(self):
        self.temp.cleanup()

    @staticmethod
    def write_json(path, value):
        path.write_text(json.dumps(value), encoding='utf-8')

    def request(self):
        return viewpoint_supervisor.request_failed_collector_recovery(
            self.root, now=self.now, owner_probe=self.owner_probe,
            browser_probe=self.browser_probe)

    def test_status_only_includes_sanitized_failure_for_current_startup(self):
        started = '2026-12-10T10:28:00+00:00'
        lifecycle = json.loads(self.lifecycle_path.read_text(encoding='utf-8'))
        self.write_json(self.lifecycle_path, {**lifecycle, 'started_at_utc': started})
        diagnostic = self.folder / 'viewpoint-startup-diagnostic.json'
        base = {'process_id': lifecycle['process_id'], 'recorded_at_utc': started}
        for data, expected in (
            ({**base, 'failure_class': 'WORKSHEET_NOT_DISCOVERED'}, 'WORKSHEET_NOT_DISCOVERED'),
            ({**base, 'failure_class': 'AUTHENTICATION_FORM_VISIBLE'}, 'AUTHENTICATION_FORM_VISIBLE'),
            ({**base, 'process_id': 10, 'failure_class': 'OST_NAVIGATION_NOT_COMMITTED'}, None),
            ({**base, 'recorded_at_utc': '2026-12-10T10:10:00+00:00',
              'failure_class': 'AUTHENTICATION_FORM_VISIBLE'}, None),
            ({**base, 'failure_class': 'untrusted broker data'}, None),
        ):
            self.write_json(diagnostic, data)
            status = viewpoint_supervisor.failed_collector_recovery_status(self.root, now=self.now)
            self.assertEqual(status['startup_failure_class'], expected)
            self.assertEqual(status['broker_authentication_state'], 'UNVERIFIED')

    def test_one_recovery_is_consumed_without_resetting_automatic_attempts(self):
        requested = self.request()
        self.assertEqual(requested['state'], 'FAILED_RECOVERY_REQUESTED')
        launches = []
        event = viewpoint_supervisor.run_once(
            self.root, now=self.now, owner_probe=self.owner_probe,
            browser_probe=self.browser_probe,
            launcher=lambda _root, _log: launches.append(12345) or 12345)
        self.assertEqual(event['state'], 'FAILED_RECOVERY_LAUNCHED')
        self.assertEqual(launches, [12345])
        state = json.loads(self.state_path.read_text(encoding='utf-8'))
        self.assertEqual(state['attempts'], 2)
        self.assertEqual(state['failed_recovery_attempts'], 1)
        marker = viewpoint_supervisor.read_maintenance_marker(self.folder)
        self.assertEqual(marker['phase'], 'FAILED_RECOVERY_STARTED')

        repeated = viewpoint_supervisor.run_once(
            self.root, now=self.now, owner_probe=self.owner_probe,
            browser_probe=self.browser_probe,
            launcher=lambda _root, _log: launches.append(67890) or 67890)
        self.assertEqual(repeated['state'], 'DAILY_ATTEMPT_LIMIT')
        self.assertEqual(launches, [12345])
        marker.update(phase='FAILED_RECOVERY_FAILED', state='TARGET_CLOSED_AGAIN')
        viewpoint_supervisor.write_maintenance_marker(self.folder, marker)
        self.assertEqual(self.request()['state'], 'DAILY_FAILED_RECOVERY_LIMIT')

    def test_authenticated_login_failure_can_use_one_shot_recovery(self):
        lifecycle = json.loads(self.lifecycle_path.read_text(encoding='utf-8'))
        lifecycle.update(
            exit_reason='VIEWPOINT_PANEL_NOT_VERIFIED',
            error_type='ViewPointLaunchNotObserved',
            broker_authentication_state='AUTHENTICATION_REQUIRED',
            started_at_utc='2026-12-10T10:28:00+00:00',
        )
        self.write_json(self.lifecycle_path, lifecycle)
        self.write_json(self.folder / 'viewpoint-startup-diagnostic.json', {
            'process_id': lifecycle['process_id'],
            'recorded_at_utc': '2026-12-10T10:28:15+00:00',
            'failure_class': 'AUTHENTICATION_FORM_VISIBLE',
        })

        self.assertEqual(self.request()['state'], 'FAILED_RECOVERY_REQUESTED')
        launches = []
        event = viewpoint_supervisor.run_once(
            self.root, now=self.now, owner_probe=self.owner_probe,
            browser_probe=self.browser_probe,
            launcher=lambda _root, _log: launches.append(12345) or 12345)
        self.assertEqual(event['state'], 'FAILED_RECOVERY_LAUNCHED')
        self.assertEqual(launches, [12345])
        state = json.loads(self.state_path.read_text(encoding='utf-8'))
        self.assertEqual(state['attempts'], 2)
        self.assertEqual(state['failed_recovery_attempts'], 1)

    def test_other_unverified_panel_failures_do_not_use_authentication_recovery(self):
        lifecycle = json.loads(self.lifecycle_path.read_text(encoding='utf-8'))
        lifecycle.update(
            exit_reason='VIEWPOINT_PANEL_NOT_VERIFIED',
            error_type='ViewPointLaunchNotObserved',
            broker_authentication_state='AUTHENTICATION_REQUIRED',
            started_at_utc='2026-12-10T10:28:00+00:00',
        )
        self.write_json(self.lifecycle_path, lifecycle)
        self.write_json(self.folder / 'viewpoint-startup-diagnostic.json', {
            'process_id': lifecycle['process_id'],
            'recorded_at_utc': '2026-12-10T10:28:15+00:00',
            'failure_class': 'WORKSHEET_NOT_DISCOVERED',
        })

        self.assertEqual(self.request()['state'], 'FAILED_COLLECTOR_NOT_RECOVERABLE')

    def test_active_owner_blocks_recovery(self):
        result = viewpoint_supervisor.request_failed_collector_recovery(
            self.root, now=self.now, owner_probe=lambda _path: 'RUNNING',
            browser_probe=self.browser_probe)
        self.assertEqual(result['state'], 'COLLECTOR_OWNER_RUNNING')
        self.assertIsNone(viewpoint_supervisor.read_maintenance_marker(self.folder))

    def test_pending_request_blocks_recovery_without_deleting_request(self):
        pending = self.folder / 'viewpoint-requests' / (('a' * 32) + '.json')
        pending.write_text('{"kind":"portfolio"}', encoding='utf-8')
        result = self.request()
        self.assertEqual(result['state'], 'PENDING_VIEWPOINT_REQUESTS')
        self.assertTrue(pending.exists())
        self.assertIsNone(viewpoint_supervisor.read_maintenance_marker(self.folder))

    def test_dedicated_profile_owner_blocks_recovery(self):
        result = viewpoint_supervisor.request_failed_collector_recovery(
            self.root, now=self.now, owner_probe=self.owner_probe,
            browser_probe=lambda _path: 'DEDICATED_PROFILE_IN_USE')
        self.assertEqual(result['state'], 'COLLECTOR_BROWSER_UNAVAILABLE')

    def test_cooldown_blocks_recovery(self):
        state = json.loads(self.state_path.read_text(encoding='utf-8'))
        state['last_start_at_utc'] = '2026-12-10T10:25:00+00:00'
        self.write_json(self.state_path, state)
        self.assertEqual(self.request()['state'], 'RESTART_COOLDOWN')

    def test_live_heartbeat_blocks_recovery(self):
        heartbeat = self.folder / 'viewpoint-requests' / 'heartbeat'
        heartbeat.write_text('alive', encoding='utf-8')
        os.utime(heartbeat, (self.now.timestamp(), self.now.timestamp()))
        result = self.request()
        self.assertEqual(result['state'], 'COLLECTOR_HEARTBEAT_PRESENT')


if __name__ == '__main__':
    unittest.main()
