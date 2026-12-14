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

    def test_unavailable_configured_edge_never_launches_a_second_profile(self):
        now = datetime(2026, 12, 10, 8, 0, tzinfo=timezone.utc)
        state = {'date_sast': '2026-12-10', 'attempts': 0}
        result = viewpoint_supervisor.startup_decision(
            owner_state='FREE', browser_state='CDP_ENDPOINT_UNAVAILABLE',
            heartbeat='MISSING', state=state, lifecycle=None, now=now)

        self.assertEqual(result, 'CDP_BROWSER_UNAVAILABLE')
        self.assertEqual(
            viewpoint_supervisor.supervisor_exit_code({'state': result}), 2)

    def test_csv_capability_does_not_gate_ost_start_or_audited_recovery(self):
        common = dict(
            owner_state='FREE', browser_state='CDP_DOWNLOAD_CANARY_REQUIRED',
            heartbeat='MISSING', state={'date_sast': '2026-12-13', 'attempts': 1},
            lifecycle={'state': 'EXITED'},
            now=datetime(2026, 12, 13, 10, 0, tzinfo=timezone.utc),
        )

        self.assertEqual(
            viewpoint_supervisor.startup_decision(**common),
            'START_REQUIRED')
        self.assertEqual(
            viewpoint_supervisor.startup_decision(
                **common, failed_recovery_requested=True),
            'FAILED_RECOVERY_START_REQUIRED')

    def test_canary_timeout_uses_normal_cooldown_and_daily_limit(self):
        lifecycle = {
            'state': 'EXITED',
            'exit_reason': 'COLLECTOR_ERROR',
            'error_type': 'TimeoutError',
            'stage': 'verify existing Edge download handling',
        }
        common = dict(
            owner_state='FREE', browser_state='CDP_DOWNLOAD_CANARY_REQUIRED',
            heartbeat='MISSING', lifecycle=lifecycle,
            now=datetime(2026, 12, 14, 5, 50, tzinfo=timezone.utc),
        )

        self.assertEqual(
            viewpoint_supervisor.startup_decision(
                **common,
                state={'date_sast': '2026-12-14', 'attempts': 2}),
            'DAILY_ATTEMPT_LIMIT')
        self.assertEqual(
            viewpoint_supervisor.startup_decision(
                **common,
                state={'date_sast': '2026-12-13', 'attempts': 1}),
            'START_REQUIRED')
        self.assertEqual(
            viewpoint_supervisor.startup_decision(
                **common, state={'date_sast': '2026-12-14', 'attempts': 1,
                                 'last_start_at_utc': '2026-12-14T05:42:00+00:00'}),
            'RESTART_COOLDOWN')

    def test_authentication_failure_does_not_open_a_new_login_on_the_next_sast_day(self):
        now = datetime(2026, 12, 13, 8, 0, tzinfo=timezone.utc)
        lifecycle = {
            'state': 'EXITED',
            'started_at_utc': '2026-12-12T05:50:00+00:00',
            'exit_reason': 'VIEWPOINT_PANEL_NOT_VERIFIED',
            'broker_authentication_state': 'AUTHENTICATION_REQUIRED',
        }
        common = dict(
            owner_state='FREE', browser_state='NONE', heartbeat='MISSING',
            state={'date_sast': '2026-12-13', 'attempts': 0},
            lifecycle=lifecycle, now=now)

        self.assertEqual(
            viewpoint_supervisor.startup_decision(**common),
            'AUTHENTICATION_REQUIRED')
        self.assertEqual(
            viewpoint_supervisor.startup_decision(
                **common, failed_recovery_requested=True),
            'FAILED_RECOVERY_START_REQUIRED')
        attached = dict(common, browser_state='CDP_READY')
        self.assertEqual(
            viewpoint_supervisor.startup_decision(**attached), 'AUTHENTICATION_REQUIRED')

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
            patch.object(viewpoint_supervisor, 'load_edge_connection_config',
                         return_value=None),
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

    def test_probe_inspects_tab_labels_for_hidden_broker_tabs(self):
        state, run = self.run_probe('BROKER_SESSION_UNCERTAIN\r\n')
        self.assertEqual(state, 'BROKER_SESSION_UNCERTAIN')
        script = run.call_args.args[0][-1]
        self.assertIn('ControlType]::TabItem', script)
        self.assertIn('FindAll(', script)
        self.assertIn('standard online share trading', script)

    def test_probe_fails_closed_on_unexpected_process_output(self):
        with self.assertRaisesRegex(ValueError, 'invalid state'):
            self.run_probe('process_id,command_line,window_title')

    def test_probe_failure_remains_closed(self):
        with self.assertRaisesRegex(RuntimeError, 'EDGE_PROCESS_PROBE_FAILED'):
            self.run_probe('', returncode=1)

    def test_edge_inspect_active_port_is_ready_for_one_collector_attachment(self):
        with TemporaryDirectory() as folder:
            local_app_data = Path(folder)
            edge_data = local_app_data / 'Microsoft' / 'Edge' / 'User Data'
            (edge_data / 'Profile 7').mkdir(parents=True)
            (edge_data / 'Local State').write_text(json.dumps({
                'profile': {
                    'last_active_profiles': ['Profile 7'],
                    'info_cache': {'Profile 7': {'name': 'Open profile'}},
                },
            }), encoding='utf-8')
            (edge_data / 'DevToolsActivePort').write_text(
                '49222\n/devtools/browser/test\n', encoding='ascii')
            with (
                patch.dict('os.environ', {'LOCALAPPDATA': str(local_app_data)}),
                patch.object(
                    viewpoint_supervisor, 'edge_endpoint_state',
                    side_effect=lambda config: (
                        config.update(websocket_path='/devtools/browser/test')
                        or 'CDP_READY')) as endpoint_state,
                patch.object(viewpoint_supervisor.subprocess, 'run') as process_probe,
            ):
                state = viewpoint_supervisor._browser_process_state_for_profile(
                    Path(folder) / 'collector' / 'viewpoint-edge-profile')
                self.assertEqual(state, 'CDP_READY')
                endpoint_state.assert_called_once()
                self.assertEqual(endpoint_state.call_args.args[0]['port'], 49222)
                process_probe.assert_not_called()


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

    def test_one_shot_recovery_can_reuse_verified_cdp_profile(self):
        self.browser_probe = lambda _path: 'CDP_DOWNLOAD_CANARY_REQUIRED'

        requested = self.request()

        self.assertEqual(requested['state'], 'FAILED_RECOVERY_REQUESTED')
        launches = []
        event = viewpoint_supervisor.run_once(
            self.root, now=self.now, owner_probe=self.owner_probe,
            browser_probe=self.browser_probe,
            launcher=lambda _root, _log: launches.append(12345) or 12345)
        self.assertEqual(event['state'], 'FAILED_RECOVERY_LAUNCHED')
        self.assertEqual(launches, [12345])

    def attached_loss(self, **overrides):
        self.write_json(self.folder / 'viewpoint-edge-attach-only.json',
                        {'schema': 'viewpoint-edge-attach-only-v1'})
        self.browser_probe = lambda _: 'CDP_READY'
        lifecycle = {
            'state': 'EXITED', 'process_id': 6160, 'exit_code': 0, 'error_type': None,
            'exit_reason': 'ATTACHED_BROKER_CONTEXT_LOST',
            'broker_authentication_state': 'BROWSER_CONTEXT_UNAVAILABLE',
            'stage': 'serve existing OST portfolio requests',
            'started_at_utc': '2026-12-10T08:00:05+00:00',
            'recorded_at_utc': '2026-12-10T08:00:40+00:00',
        }
        lifecycle.update(overrides)
        self.write_json(self.lifecycle_path, lifecycle)

    def test_legacy_attached_loss_allows_one_attach_only_recovery(self):
        self.attached_loss()
        setup = self.root / 'scripts/setup_viewpoint_collector.ps1'
        setup.parent.mkdir()
        setup.touch()
        self.assertEqual(self.request()['state'], 'FAILED_RECOVERY_REQUESTED')
        with (patch.object(viewpoint_supervisor.shutil, 'which', return_value='powershell.exe'),
              patch.object(viewpoint_supervisor.subprocess, 'Popen') as popen):
            popen.return_value.pid = 10001
            event = viewpoint_supervisor.run_once(
                self.root, now=self.now, owner_probe=self.owner_probe, browser_probe=self.browser_probe)
        self.assertEqual(event['state'], 'FAILED_RECOVERY_LAUNCHED')
        popen.assert_called_once()
        self.assertEqual(popen.call_args.kwargs['env']['JSE_VIEWPOINT_ATTACH_EXISTING_ONLY'], '1')
        state = json.loads(self.state_path.read_text())
        self.assertEqual((state['attempts'], state['failed_recovery_attempts']), (2, 1))
        self.assertEqual(self.request()['state'], 'RECOVERY_ALREADY_ACTIVE')

    def test_typed_attached_loss_requires_audited_recovery_until_next_day(self):
        self.attached_loss(exit_code=1, error_type='ATTACHED_BROKER_CONTEXT_LOST',
                           stage='serve existing ViewPoint chart requests')
        lifecycle = json.loads(self.lifecycle_path.read_text())
        decision = dict(owner_state='FREE', heartbeat='MISSING', lifecycle=lifecycle,
                        state={'date_sast': '2026-12-10', 'attempts': 1})
        self.assertEqual(viewpoint_supervisor.startup_decision(
            **decision, now=self.now, browser_state='CDP_READY'), 'ATTACHED_BROKER_CONTEXT_LOST')
        self.assertEqual(viewpoint_supervisor.startup_decision(
            **decision, now=self.now.replace(day=11), browser_state='NONE'), 'CDP_BROWSER_UNAVAILABLE')
        self.assertEqual(viewpoint_supervisor.startup_decision(
            **decision, now=self.now.replace(day=11), browser_state='CDP_READY'), 'START_REQUIRED')
        self.assertEqual(self.request()['state'], 'FAILED_RECOVERY_REQUESTED')
        event = viewpoint_supervisor.run_once(
            self.root, now=self.now, owner_probe=self.owner_probe, browser_probe=self.browser_probe,
            launcher=lambda *_: 12345)
        self.assertEqual(event['state'], 'FAILED_RECOVERY_LAUNCHED')

    def test_ordinary_clean_exits_and_inconsistent_loss_receipts_remain_blocked(self):
        for change in ({'exit_reason': 'COLLECTOR_STOPPED_CLEANLY'}, {'stage': 'open dedicated browser profile'},
                       {'broker_authentication_state': 'UNVERIFIED'}, {'exit_code': 1},
                       {'error_type': 'ATTACHED_BROKER_CONTEXT_LOST'}, {'exit_code': False}):
            with self.subTest(change=change):
                self.attached_loss(**change)
                self.assertEqual(self.request()['state'], 'FAILED_COLLECTOR_NOT_RECOVERABLE')
                self.assertIsNone(viewpoint_supervisor.read_maintenance_marker(self.folder))

    def test_attached_loss_requires_endpoint_and_attach_only_policy_at_admission(self):
        self.attached_loss()
        for state in ('NONE', 'UNRELATED_EDGE_PRESENT', 'CDP_ENDPOINT_UNAVAILABLE',
                      'CDP_DOWNLOAD_CANARY_REQUIRED'):
            with self.subTest(state=state):
                self.browser_probe = lambda _: state
                self.assertEqual(self.request()['state'], 'COLLECTOR_BROWSER_UNAVAILABLE')
        self.browser_probe = lambda _: 'CDP_READY'
        (self.folder / 'viewpoint-edge-attach-only.json').unlink()
        self.assertEqual(self.request()['state'], 'COLLECTOR_BROWSER_UNAVAILABLE')
        self.assertIsNone(viewpoint_supervisor.read_maintenance_marker(self.folder))

    def test_attached_loss_rechecks_endpoint_and_receipt_immediately_before_launch(self):
        self.attached_loss()
        self.assertEqual(self.request()['state'], 'FAILED_RECOVERY_REQUESTED')
        for changed in ('endpoint', 'policy', 'lifecycle'):
            with self.subTest(changed=changed):
                self.attached_loss()
                probes = []

                def probe(_):
                    probes.append(True)
                    if len(probes) == 1:
                        return 'CDP_READY'
                    if changed == 'policy':
                        (self.folder / 'viewpoint-edge-attach-only.json').unlink(missing_ok=True)
                    elif changed == 'lifecycle':
                        self.attached_loss(started_at_utc='2026-12-10T08:00:10+00:00')
                    return 'NONE' if changed == 'endpoint' else 'CDP_READY'

                event = viewpoint_supervisor.run_once(
                    self.root, now=self.now, owner_probe=self.owner_probe,
                    browser_probe=probe, launcher=lambda *_: self.fail('unexpected launch'))
                expected = ('FAILED_RECOVERY_REQUEST_INVALID' if changed == 'lifecycle'
                            else 'COLLECTOR_BROWSER_UNAVAILABLE')
                self.assertEqual(event['state'], expected)
                self.assertEqual(len(probes), 2)
                state = json.loads(self.state_path.read_text())
                self.assertEqual(state.get('failed_recovery_attempts', 0), 0)

    def test_scheduled_supervisor_obeys_limit_when_canary_is_missing(self):
        self.browser_probe = lambda _path: 'CDP_DOWNLOAD_CANARY_REQUIRED'
        launches = []

        event = viewpoint_supervisor.run_once(
            self.root, now=self.now, owner_probe=self.owner_probe,
            browser_probe=self.browser_probe,
            launcher=lambda _root, _log: launches.append(12345) or 12345)

        self.assertEqual(event['state'], 'DAILY_ATTEMPT_LIMIT')
        self.assertEqual(launches, [])

    def test_remaining_automatic_start_retires_stale_recovery_marker(self):
        now = datetime(2026, 12, 13, 12, 0, tzinfo=timezone.utc)
        self.write_json(self.state_path, {
            'schema': 'viewpoint-supervisor-state-v1',
            'date_sast': '2026-12-13',
            'attempts': 1,
            'failed_recovery_attempts': 1,
        })
        self.write_json(self.lifecycle_path, {
            'state': 'EXITED',
            'exit_code': 1,
            'exit_reason': 'COLLECTOR_ERROR',
            'error_type': 'TimeoutError',
            'stage': 'verify existing Edge download handling',
            'process_id': 84064,
            'started_at_utc': '2026-12-13T10:04:13+00:00',
            'recorded_at_utc': '2026-12-13T10:05:00+00:00',
            'broker_authentication_state': 'UNVERIFIED',
        })
        self.write_json(self.folder / 'viewpoint-maintenance.json', {
            'schema': 'viewpoint-maintenance-v1',
            'phase': 'FAILED_RECOVERY_STARTED',
            'state': 'LAUNCHED',
            'request_id': 'a' * 32,
            'launched_at_utc': '2026-12-13T10:04:00+00:00',
            'launch_process_id': 85220,
            'failed_process_id': 84064,
            'failed_error_type': 'TimeoutError',
        })
        self.browser_probe = lambda _path: 'CDP_DOWNLOAD_CANARY_REQUIRED'
        launches = []

        event = viewpoint_supervisor.run_once(
            self.root, now=now, owner_probe=self.owner_probe,
            browser_probe=self.browser_probe,
            launcher=lambda _root, _log: launches.append(95220) or 95220)

        self.assertEqual(event['state'], 'START_REQUIRED')
        self.assertEqual(launches, [95220])
        self.assertEqual(event['maintenance_phase'], 'FAILED_RECOVERY_FAILED')
        marker = json.loads((self.folder / 'viewpoint-maintenance.json').read_text(
            encoding='utf-8'))
        self.assertEqual(marker['state'], 'STALE_PRIOR_RECOVERY_SUPERSEDED')
        self.assertEqual(marker['resolution_reason'], 'SCHEDULED_RETRY_AFTER_CONFIRMED_EXIT')
        state = json.loads(self.state_path.read_text(encoding='utf-8'))
        self.assertEqual(state['date_sast'], '2026-12-13')
        self.assertEqual(state['attempts'], 2)
        self.assertEqual(state['failed_recovery_attempts'], 1)
        events = (self.folder / 'viewpoint-supervisor.jsonl').read_text(
            encoding='utf-8')
        self.assertIn('STALE_FAILED_RECOVERY_RETIRED', events)

    def test_attached_launch_locks_out_fallback_when_edge_disappears(self):
        self.state_path.unlink()
        setup = self.root / 'scripts/setup_viewpoint_collector.ps1'
        setup.parent.mkdir()
        setup.touch()
        with (patch.object(viewpoint_supervisor.shutil, 'which', return_value='powershell.exe'),
              patch.object(viewpoint_supervisor.subprocess, 'Popen') as popen):
            popen.return_value.pid = 10001
            event = viewpoint_supervisor.run_once(
                self.root, now=self.now, owner_probe=self.owner_probe,
                browser_probe=lambda _: 'CDP_READY')
        self.assertEqual(event['launched_process_id'], 10001)
        self.assertEqual(popen.call_args.kwargs['env']['JSE_VIEWPOINT_ATTACH_EXISTING_ONLY'], '1')
        with patch.object(viewpoint_supervisor, 'load_edge_connection_config', return_value=None):
            event = viewpoint_supervisor.run_once(
                self.root, now=self.now, owner_probe=self.owner_probe,
                launcher=lambda *_: self.fail('unexpected second login'))
        self.assertEqual(event['state'], 'CDP_BROWSER_UNAVAILABLE')

    def test_verified_ost_owner_releases_recovery_gate_for_manual_requests(self):
        marker = {'schema': 'viewpoint-maintenance-v1', 'phase': 'FAILED_RECOVERY_STARTED',
                  'state': 'LAUNCHED', 'launched_at_utc': '2026-12-10T10:29:10+00:00'}
        viewpoint_supervisor.write_maintenance_marker(self.folder, marker)
        self.write_json(self.lifecycle_path, {
            'state': 'OST_SESSION_VERIFIED', 'process_id': 1234,
            'broker_authentication_state': 'OST_SESSION_VERIFIED_AT_STARTUP',
            'started_at_utc': '2026-12-10T10:29:20+00:00',
        })
        heartbeat = self.folder / 'viewpoint-requests/heartbeat'
        heartbeat.touch()
        os.utime(heartbeat, (self.now.timestamp(), self.now.timestamp()))
        event = viewpoint_supervisor.run_once(
            self.root, now=self.now, owner_probe=lambda _: 'RUNNING',
            launcher=lambda *_: self.fail('duplicate owner'))
        self.assertEqual(event['state'], 'OWNER_RUNNING')
        self.assertEqual(event['maintenance_phase'], 'FAILED_RECOVERY_VERIFIED')

    def test_later_exited_collector_retires_stale_started_recovery_marker(self):
        self.write_json(self.lifecycle_path, {
            'state': 'EXITED',
            'exit_code': 1,
            'exit_reason': 'COLLECTOR_ERROR',
            'error_type': 'TargetClosedError',
            'process_id': 6160,
            'started_at_utc': '2026-12-10T10:10:00+00:00',
            'recorded_at_utc': '2026-12-10T10:20:00+00:00',
            'broker_authentication_state': 'UNVERIFIED',
        })
        self.write_json(self.folder / 'viewpoint-maintenance.json', {
            'schema': 'viewpoint-maintenance-v1',
            'phase': 'FAILED_RECOVERY_STARTED',
            'state': 'LAUNCHED',
            'request_id': 'a' * 32,
            'launched_at_utc': '2026-12-09T10:00:00+00:00',
            'launch_process_id': 74216,
            'failed_process_id': 5000,
            'failed_error_type': 'TargetClosedError',
        })
        self.browser_probe = lambda _path: 'CDP_READY'

        requested = self.request()

        self.assertEqual(requested['state'], 'FAILED_RECOVERY_REQUESTED')
        events = (self.folder / 'viewpoint-supervisor.jsonl').read_text(
            encoding='utf-8')
        self.assertIn('STALE_FAILED_RECOVERY_RETIRED', events)
        marker = json.loads((self.folder / 'viewpoint-maintenance.json').read_text(
            encoding='utf-8'))
        self.assertEqual(marker['phase'], 'FAILED_RECOVERY_REQUESTED')
        self.assertNotEqual(marker['request_id'], 'a' * 32)

    def test_live_started_recovery_marker_remains_active(self):
        self.write_json(self.folder / 'viewpoint-maintenance.json', {
            'schema': 'viewpoint-maintenance-v1',
            'phase': 'FAILED_RECOVERY_STARTED',
            'state': 'LAUNCHED',
            'request_id': 'a' * 32,
            'launched_at_utc': '2026-12-10T10:00:00+00:00',
            'launch_process_id': 74216,
            'failed_process_id': 5000,
            'failed_error_type': 'TargetClosedError',
        })

        requested = self.request()

        self.assertEqual(requested['state'], 'RECOVERY_ALREADY_ACTIVE')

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
