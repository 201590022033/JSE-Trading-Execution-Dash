import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from application.strategy_radar.viewpoint_collector import (
    _isolated_futures_store_path,
    _record_collector_lifecycle,
    ViewPointCollector,
    _wait_for_ost_launch,
)
from application.strategy_radar.viewpoint_maintenance import (
    read_maintenance_marker,
    write_maintenance_marker,
)
from application.strategy_radar.viewpoint_export_coord import (
    FUTURES_SOURCE_INTERVAL_MINUTES,
    FUTURES_INSTRUMENT_POLICIES,
    futures_acquisition_cadence,
    futures_source_interval,
    automatic_futures_slot,
    request_kind,
    validate_futures_download,
)
from application.strategy_radar.viewpoint_supervisor import (
    MAX_START_ATTEMPTS_PER_DAY,
    _planned_maintenance_release_confirmed,
    _browser_process_state,
    _collector_owner_state,
    request_maintenance_restart,
    run_once,
    startup_decision,
)


UTC = timezone.utc
SAST = timezone(timedelta(hours=2))
ROOT = Path(__file__).resolve().parent
NOW = datetime(2026, 12, 9, 6, 0, tzinfo=UTC)


def sast_time(hour, minute, second=0, day=9, year=2026):
    return datetime(year, 12, day, hour, minute, second, tzinfo=SAST).astimezone(UTC)


class FuturesRecoveryTests(unittest.TestCase):
    def test_derivatives_completed_bar_window_and_unknown_calendar(self):
        self.assertIsNone(automatic_futures_slot(sast_time(8, 59, 59)))
        self.assertEqual(
            automatic_futures_slot(sast_time(9, 0, 20)),
            'bar:30m:2026-12-09T06:30:00+00:00',
        )
        self.assertEqual(
            automatic_futures_slot(sast_time(17, 30, 20)),
            'bar:30m:2026-12-09T15:00:00+00:00',
        )
        self.assertEqual(
            automatic_futures_slot(sast_time(17, 30, 21)),
            None,
        )
        self.assertIsNone(automatic_futures_slot(sast_time(9, 0, day=12)))
        self.assertIsNone(automatic_futures_slot(sast_time(17, 35, 20)))
        self.assertIsNone(automatic_futures_slot(sast_time(9, 0, day=4, year=2027)))

    def test_native_futures_download_and_request_use_thirty_minute_rows(self):
        self.assertEqual(FUTURES_SOURCE_INTERVAL_MINUTES, 30)
        command = {
            'kind': 'futures', 'contract_id': 'ALSI-DEC26.EDM',
            'interval_minutes': FUTURES_SOURCE_INTERVAL_MINUTES,
        }
        self.assertEqual(request_kind(command), 'futures')
        raw = (
            b'Date,Open,High,Low,Close,% Change,% Change vs Average,Volume\n'
            b'2026-12-10T06:30:00Z,100,102,99,101,1,0,10\n'
            b'2026-12-10T07:00:00Z,101,103,100,102,1,0,11\n'
        )
        checked = validate_futures_download(
            raw, contract_id='ALSI-DEC26.EDM', table_symbol='ALSI-DEC26.EDM',
            acquisition_time_utc='2026-12-10T07:31:00Z', interval_minutes=30)
        self.assertEqual(checked['interval_minutes'], 30)
        self.assertEqual(checked['source_rows'], 2)
        self.assertEqual(checked['latest_completed_start_utc'], '2026-12-10T07:00:00+00:00')
        with self.assertRaisesRegex(ValueError, '30-minute bar'):
            validate_futures_download(
                raw.replace(b'06:30:00Z', b'06:35:00Z'),
                contract_id='ALSI-DEC26.EDM', table_symbol='ALSI-DEC26.EDM',
                acquisition_time_utc='2026-12-10T07:31:00Z', interval_minutes=30)

    def test_native_five_minute_remains_allowed_and_interval_is_per_contract(self):
        for contract in ('ALSI-DEC26.EDM', 'ALSIMN-DEC26.EDM'):
            self.assertIn(5, FUTURES_INSTRUMENT_POLICIES[contract]['allowed_native_intervals'])
            self.assertEqual(futures_source_interval(contract), 30)
            self.assertEqual(futures_acquisition_cadence(contract), 30)
            self.assertEqual(request_kind({
                'kind': 'futures', 'contract_id': contract, 'interval_minutes': 5,
            }), 'futures')

        raw = (
            b'Date,Open,High,Low,Close,% Change,% Change vs Average,Volume\n'
            b'2026-12-10T07:00:00Z,100,102,99,101,1,0,10\n'
            b'2026-12-10T07:05:00Z,101,103,100,102,1,0,11\n'
        )
        checked = validate_futures_download(
            raw, contract_id='ALSI-DEC26.EDM', table_symbol='ALSI-DEC26.EDM',
            acquisition_time_utc='2026-12-10T07:11:00Z', interval_minutes=5)
        self.assertEqual(checked['interval_minutes'], 5)
        self.assertEqual(checked['source_rows'], 2)

    def test_late_five_minute_acquisition_keeps_source_clock_without_inferred_delay(self):
        raw = (
            b'Date,Open,High,Low,Close,% Change,% Change vs Average,Volume\n'
            b'2026-12-10T06:00:00Z,100,102,99,101,1,0,10\n'
            b'2026-12-10T06:05:00Z,101,103,100,102,1,0,11\n'
        )
        checked = validate_futures_download(
            raw, contract_id='ALSIMN-DEC26.EDM', table_symbol='ALSIMN-DEC26.EDM',
            acquisition_time_utc='2026-12-10T07:31:00Z', interval_minutes=5)

        self.assertEqual(checked['interval_minutes'], 5)
        self.assertEqual(checked['latest_source_start_utc'], '2026-12-10T06:05:00+00:00')
        self.assertEqual(checked['latest_completed_start_utc'], '2026-12-10T06:05:00+00:00')
        self.assertEqual(checked['acquired_at_utc'], '2026-12-10T07:31:00+00:00')
        self.assertNotIn('publication_delay_seconds', checked)

    def test_source_resolution_and_request_cadence_are_independent(self):
        from application.strategy_radar import viewpoint_export_coord as coord

        contract = 'ALSI-DEC26.EDM'
        policy = dict(coord.FUTURES_INSTRUMENT_POLICIES[contract])
        policy['source_interval_minutes'] = 5
        policy['acquisition_cadence_minutes'] = 30
        with patch.dict(coord.FUTURES_INSTRUMENT_POLICIES,
                        {contract: policy}):
            self.assertEqual(futures_source_interval(contract), 5)
            self.assertEqual(futures_acquisition_cadence(contract), 30)
            self.assertEqual(
                automatic_futures_slot(sast_time(9, 0, 20), contract),
                'bar:30m:2026-12-09T06:30:00+00:00',
            )

    def test_futures_store_must_not_point_into_another_checkout(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            operational = base / 'operational'
            development = base / 'development'
            external = base / 'external'
            for checkout in (operational, development):
                (checkout / '.git').mkdir(parents=True)
            collector_folder = operational / 'runtime' / 'local-swing-data' / 'strategy-radar'
            operational_store = operational / 'runtime' / 'project-b-audit' / 'project_b_futures.sqlite3'
            development_store = development / 'runtime' / 'project-b-audit' / 'project_b_futures.sqlite3'
            external_store = external / 'project_b_futures.sqlite3'

            self.assertEqual(
                _isolated_futures_store_path(collector_folder, str(operational_store)),
                operational_store.resolve(),
            )
            self.assertIsNone(
                _isolated_futures_store_path(collector_folder, str(development_store)),
            )
            self.assertEqual(
                _isolated_futures_store_path(collector_folder, str(external_store)),
                external_store.resolve(),
            )

    def test_startup_lifecycle_records_authentication_separately(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            _record_collector_lifecycle(
                folder, state='PANEL_VERIFIED', stage='serve chart requests',
                started_at_utc=NOW.isoformat(),
                broker_authentication_state='VIEWPOINT_PANEL_VERIFIED_AT_STARTUP',
            )
            receipt = json.loads(
                (folder / 'viewpoint-collector-lifecycle.json').read_text(encoding='utf-8')
            )
            self.assertEqual(receipt['state'], 'PANEL_VERIFIED')
            self.assertEqual(
                receipt['broker_authentication_state'],
                'VIEWPOINT_PANEL_VERIFIED_AT_STARTUP',
            )
            self.assertIsInstance(receipt['process_id'], int)


class ViewPointStartupTests(unittest.TestCase):
    def test_explicit_recovery_overrides_recorded_auth_failure_only(self):
        lifecycle = {
            'state': 'EXITED',
            'started_at_utc': NOW.isoformat(),
            'exit_code': 1,
            'exit_reason': 'VIEWPOINT_PANEL_NOT_VERIFIED',
            'error_type': 'ViewPointLaunchNotObserved',
            'broker_authentication_state': 'AUTHENTICATION_REQUIRED',
        }
        state = {'date_sast': NOW.astimezone(SAST).date().isoformat(), 'attempts': 1}
        self.assertEqual(
            startup_decision(
                owner_state='FREE', browser_state='NONE', heartbeat='MISSING',
                state=state, lifecycle=lifecycle, now=NOW,
            ),
            'AUTHENTICATION_REQUIRED',
        )
        self.assertEqual(
            startup_decision(
                owner_state='FREE', browser_state='NONE', heartbeat='MISSING',
                state=state, lifecycle=lifecycle, now=NOW,
                failed_recovery_requested=True,
            ),
            'FAILED_RECOVERY_START_REQUIRED',
        )

    def test_ost_launcher_click_timeout_falls_back_to_keyboard(self):
        from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

        class Locator:
            def __init__(self, *, visible=False, on_press=None):
                self.visible = visible
                self.on_press = on_press
                self.click_options = None
                self.focused = False
                self.pressed = None

            @property
            def first(self):
                return self

            def count(self):
                return 1

            def is_visible(self):
                return self.visible

            def click(self, **kwargs):
                self.click_options = kwargs
                raise PlaywrightTimeoutError('click timed out')

            def focus(self):
                self.focused = True

            def press(self, key, **kwargs):
                self.pressed = key
                self.on_press()

        class Frame:
            url = 'https://securities.standardbank.co.za/ost/'

            def __init__(self, link):
                self.link = link

            def get_by_role(self, *_args, **_kwargs):
                return self.link

        class Page:
            def __init__(self, url, *, frames=(), visible=False):
                self.url = url
                self.frames = list(frames)
                self.visible = visible

            def is_closed(self):
                return False

            def get_by_role(self, *_args, **_kwargs):
                return Locator(visible=self.visible)

            def locator(self, selector):
                if selector == '#worksheetTabs':
                    return Locator(visible=self.visible)
                return SimpleNamespace(count=lambda: 0)

            def wait_for_timeout(self, _milliseconds):
                return None

        class Context:
            pages = []

        context = Context()
        chart = Page('https://viewpoint.iress.co.za/st/', visible=True)
        link = Locator(visible=True, on_press=lambda: context.pages.append(chart))
        ost = Page(
            'https://securities.standardbank.co.za/ost/',
            frames=[Frame(link)],
        )
        context.pages = [ost]

        result = _wait_for_ost_launch(context, ost, timeout_seconds=1)

        self.assertIs(result, chart)
        self.assertEqual(link.click_options, {'timeout': 2000, 'no_wait_after': True})
        self.assertTrue(link.focused)
        self.assertEqual(link.pressed, 'Enter')


class CollectorSupervisorTests(unittest.TestCase):
    def run_supervisor(self, root, now=NOW, *, owner='FREE',
                       browser_state='NONE', launcher=None):
        return run_once(
            root, now=now,
            owner_probe=lambda _path: owner,
            browser_probe=lambda _profile: browser_state,
            launcher=launcher or (lambda _root, _log: 12345),
        )

    def test_unrelated_edge_process_does_not_block_start(self):
        with tempfile.TemporaryDirectory() as temporary:
            launches = []
            state = _browser_process_state(
                Path(temporary) / 'viewpoint-edge-profile',
                [{'command_line': 'msedge.exe --profile-directory=Default'}],
            )
            self.assertEqual(state, 'UNRELATED_EDGE_PRESENT')
            event = self.run_supervisor(
                Path(temporary),
                browser_state=state,
                launcher=lambda root, log: launches.append((root, log)) or 12345,
            )
            self.assertEqual(event['state'], 'START_REQUIRED')
            self.assertEqual(event['launched_process_id'], 12345)
            self.assertEqual(len(launches), 1)
            state = json.loads(
                (Path(temporary) / 'runtime/local-swing-data/strategy-radar'
                 / 'viewpoint-supervisor-state.json').read_text(encoding='utf-8')
            )
            self.assertEqual(state['attempts'], 1)

    def test_dedicated_profile_conflict_prevents_start(self):
        with tempfile.TemporaryDirectory() as temporary:
            profile = Path(temporary) / 'viewpoint-edge-profile'
            state = _browser_process_state(
                profile,
                [{'command_line': f'msedge.exe --user-data-dir="{profile}"'}],
            )
            self.assertEqual(state, 'DEDICATED_PROFILE_IN_USE')
            launches = []
            event = self.run_supervisor(
                Path(temporary), browser_state=state,
                launcher=lambda *_: launches.append(True),
            )
            self.assertEqual(event['state'], 'DEDICATED_PROFILE_IN_USE')
            self.assertEqual(launches, [])

    def test_explicit_broker_launch_is_uncertain_and_never_treated_as_authenticated(self):
        with tempfile.TemporaryDirectory() as temporary:
            state = _browser_process_state(
                Path(temporary) / 'viewpoint-edge-profile',
                [{'command_line': 'msedge.exe https://viewpoint.iress.co.za/st/'}],
            )
            self.assertEqual(state, 'BROKER_SESSION_UNCERTAIN')
            event = self.run_supervisor(
                Path(temporary), browser_state=state,
                launcher=lambda *_: self.fail('broker session uncertainty must block startup'),
            )
            self.assertEqual(event['state'], 'BROKER_SESSION_UNCERTAIN')
            self.assertEqual(event['broker_session_state'], 'UNVERIFIED')

    def test_broker_window_title_blocks_without_blocking_unrelated_edge_title(self):
        with tempfile.TemporaryDirectory() as temporary:
            profile = Path(temporary) / 'viewpoint-edge-profile'
            broker = _browser_process_state(
                profile, [{'command_line': 'msedge.exe', 'window_title': 'Online Trading'}],
            )
            unrelated = _browser_process_state(
                profile, [{'command_line': 'msedge.exe', 'window_title': 'WhatsApp - Personal'}],
            )
            self.assertEqual(broker, 'BROKER_SESSION_UNCERTAIN')
            self.assertEqual(unrelated, 'UNRELATED_EDGE_PRESENT')

    def test_existing_owner_and_fresh_or_stale_heartbeat_never_launches_duplicate(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            folder = root / 'runtime/local-swing-data/strategy-radar'
            queue = folder / 'viewpoint-requests'
            queue.mkdir(parents=True)
            heartbeat = queue / 'heartbeat'
            heartbeat.write_text('collector-owned', encoding='utf-8')
            os.utime(heartbeat, (NOW.timestamp(), NOW.timestamp()))
            launches = []
            fresh = self.run_supervisor(root, owner='RUNNING',
                                        launcher=lambda *_: launches.append(True))
            self.assertEqual(fresh['state'], 'OWNER_RUNNING')
            self.assertEqual(fresh['heartbeat'], 'FRESH')
            os.utime(heartbeat, (NOW.timestamp() - 300, NOW.timestamp() - 300))
            stale = self.run_supervisor(
                root, now=NOW + timedelta(minutes=5), owner='RUNNING',
                launcher=lambda *_: launches.append(True),
            )
            self.assertEqual(stale['state'], 'OWNER_RUNNING')
            self.assertEqual(stale['heartbeat'], 'STALE')
            self.assertEqual(launches, [])

    def test_owner_running_never_restarts_during_maintenance_request(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            folder = root / 'runtime/local-swing-data/strategy-radar'
            folder.mkdir(parents=True)
            write_maintenance_marker(folder, {
                'schema': 'viewpoint-maintenance-v1',
                'phase': 'REQUESTED',
                'state': 'REQUESTED',
            })
            launches = []
            event = self.run_supervisor(
                root, owner='RUNNING',
                launcher=lambda *_: launches.append(True),
            )
            self.assertEqual(event['state'], 'OWNER_RUNNING')
            self.assertEqual(launches, [])

    def test_supervisor_allows_only_confirmed_maintenance_release_to_restart(self):
        lifecycle = {
            'state': 'EXITED',
            'exit_code': 0,
            'exit_reason': 'MAINTENANCE_REQUESTED',
        }
        state = {'date_sast': NOW.astimezone(SAST).date().isoformat(),
                 'attempts': MAX_START_ATTEMPTS_PER_DAY}
        self.assertEqual(
            startup_decision(
                owner_state='FREE', browser_state='NONE', heartbeat='MISSING',
                state=state, lifecycle=lifecycle, now=NOW,
                maintenance_phase='REQUESTED',
                maintenance_release_confirmed=True,
            ),
            'START_REQUIRED',
        )
        self.assertEqual(
            startup_decision(
                owner_state='FREE', browser_state='NONE', heartbeat='MISSING',
                state=state, lifecycle=lifecycle, now=NOW,
                maintenance_phase='RESTARTING',
                maintenance_launch_started_at_utc=NOW.isoformat(),
            ),
            'MAINTENANCE_START_PENDING',
        )
        lifecycle.update(
            started_at_utc=(NOW + timedelta(seconds=1)).isoformat(),
            state='EXITED',
        )
        self.assertEqual(
            startup_decision(
                owner_state='FREE', browser_state='NONE', heartbeat='MISSING',
                state=state, lifecycle=lifecycle, now=NOW,
                maintenance_phase='RESTARTING',
                maintenance_launch_started_at_utc=NOW.isoformat(),
            ),
            'MAINTENANCE_RESTART_FAILED',
        )
        lifecycle['exit_reason'] = 'COLLECTOR_STOPPED_CLEANLY'
        self.assertEqual(
            startup_decision(
                owner_state='FREE', browser_state='NONE', heartbeat='MISSING',
                state=state, lifecycle=lifecycle, now=NOW,
                maintenance_phase='REQUESTED',
            ),
            'MAINTENANCE_RELEASE_UNCONFIRMED',
        )
        lifecycle.update(
            exit_code=1,
            exit_reason='SETUP_INCOMPLETE',
            error_type=None,
            broker_authentication_state='VIEWPOINT_PANEL_VERIFIED_AT_STARTUP',
        )
        self.assertEqual(
            startup_decision(
                owner_state='FREE', browser_state='NONE', heartbeat='MISSING',
                state=state, lifecycle=lifecycle, now=NOW,
            ),
            'LEGACY_OWNER_RELEASE_REQUIRES_MAINTENANCE',
        )
        self.assertEqual(
            startup_decision(
                owner_state='FREE', browser_state='NONE', heartbeat='MISSING',
                state=state, lifecycle=lifecycle, now=NOW,
                maintenance_phase='REQUESTED',
            ),
            'MAINTENANCE_RELEASE_UNCONFIRMED',
        )
        self.assertEqual(
            startup_decision(
                owner_state='FREE', browser_state='NONE', heartbeat='MISSING',
                state=state, lifecycle=lifecycle, now=NOW,
                maintenance_phase='REQUESTED',
                maintenance_release_confirmed=True,
            ),
            'START_REQUIRED',
        )

    def test_maintenance_restart_drains_and_restarts_through_supervisor(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            folder = root / 'runtime/local-swing-data/strategy-radar'
            queue = folder / 'viewpoint-requests'
            queue.mkdir(parents=True)
            heartbeat = queue / 'heartbeat'
            heartbeat.write_text('collector-owned', encoding='utf-8')
            now = datetime.now(timezone.utc)
            os.utime(heartbeat, (now.timestamp(), now.timestamp()))
            old_start = now - timedelta(hours=1)
            _record_collector_lifecycle(
                folder, state='PANEL_VERIFIED', stage='serve chart requests',
                started_at_utc=old_start.isoformat(),
                broker_authentication_state='VIEWPOINT_PANEL_VERIFIED_AT_STARTUP',
            )
            lifecycle_path = folder / 'viewpoint-collector-lifecycle.json'
            lifecycle = json.loads(lifecycle_path.read_text(encoding='utf-8'))
            lifecycle['process_id'] = 123
            lifecycle_path.write_text(json.dumps(lifecycle), encoding='utf-8')
            state_path = folder / 'viewpoint-supervisor-state.json'
            state_path.write_text(json.dumps({
                'schema': 'viewpoint-supervisor-state-v1',
                'date_sast': now.astimezone(SAST).date().isoformat(),
                'attempts': MAX_START_ATTEMPTS_PER_DAY,
                'failed_recovery_attempts': 1,
                'last_start_at_utc': (now - timedelta(hours=1)).isoformat(),
            }), encoding='utf-8')
            owner_calls = []
            launches = []

            def owner_probe(_lock_path):
                owner_calls.append(True)
                if len(owner_calls) == 1:
                    return 'RUNNING'
                if len(owner_calls) == 2:
                    marker = read_maintenance_marker(folder)
                    self.assertEqual(marker['phase'], 'REQUESTED')
                    marker['state'] = 'RELEASED'
                    write_maintenance_marker(folder, marker)
                    _record_collector_lifecycle(
                        folder, state='EXITED', stage='serve chart requests',
                        started_at_utc=old_start.isoformat(),
                        broker_authentication_state='VIEWPOINT_PANEL_VERIFIED_AT_STARTUP',
                        exit_code=0, exit_reason='MAINTENANCE_REQUESTED',
                    )
                    released_lifecycle = json.loads(
                        lifecycle_path.read_text(encoding='utf-8'))
                    released_lifecycle['process_id'] = 123
                    lifecycle_path.write_text(
                        json.dumps(released_lifecycle), encoding='utf-8')
                    return 'FREE'
                if len(owner_calls) == 3:
                    return 'FREE'
                return 'RUNNING'

            def launcher(_root, _log):
                launches.append(True)
                marker = read_maintenance_marker(folder)
                self.assertEqual(marker['phase'], 'RESTARTING')
                marker.update(phase='COMPLETED', state='PANEL_VERIFIED')
                write_maintenance_marker(folder, marker)
                _record_collector_lifecycle(
                    folder, state='PANEL_VERIFIED', stage='serve chart requests',
                    started_at_utc=datetime.now(timezone.utc).isoformat(),
                    broker_authentication_state='VIEWPOINT_PANEL_VERIFIED_AT_STARTUP',
                )
                lifecycle = json.loads(lifecycle_path.read_text(encoding='utf-8'))
                lifecycle['process_id'] = 456
                lifecycle_path.write_text(json.dumps(lifecycle), encoding='utf-8')
                return 789

            result = request_maintenance_restart(
                root,
                owner_probe=owner_probe,
                browser_probe=lambda _profile: 'NONE',
                launcher=launcher,
                process_probe=lambda _pid: 'COLLECTOR_PROCESS_VERIFIED',
                wait=lambda _seconds: None,
            )
            self.assertEqual(result['state'], 'MAINTENANCE_RESTART_VERIFIED')
            self.assertEqual(result['process_id'], 456)
            self.assertEqual(len(launches), 1)
            final_state = json.loads(state_path.read_text(encoding='utf-8'))
            self.assertEqual(final_state['attempts'], MAX_START_ATTEMPTS_PER_DAY)
            self.assertEqual(final_state['maintenance_restarts_today'], 1)

    def test_matching_released_maintenance_request_recovers_clean_exit(self):
        cases = ((True, 'RELEASED'), (True, 'RELEASE_TIMEOUT'),
                 (False, 'RELEASE_TIMEOUT'))
        for request_matches, marker_state in cases:
            with self.subTest(request_matches=request_matches, marker_state=marker_state):
                with tempfile.TemporaryDirectory() as temporary:
                    root = Path(temporary)
                    folder = root / 'runtime/local-swing-data/strategy-radar'
                    (folder / 'viewpoint-requests').mkdir(parents=True)
                    request_id = 'a' * 32
                    lifecycle = {
                        'schema': 'viewpoint-collector-lifecycle-v1',
                        'state': 'EXITED',
                        'stage': 'serve chart requests',
                        'started_at_utc': (NOW - timedelta(hours=1)).isoformat(),
                        'process_id': 123,
                        'broker_authentication_state': 'VIEWPOINT_PANEL_VERIFIED_AT_STARTUP',
                        'exit_code': 0,
                        'error_type': None,
                        'exit_reason': 'COLLECTOR_STOPPED_CLEANLY',
                    }
                    (folder / 'viewpoint-collector-lifecycle.json').write_text(
                        json.dumps(lifecycle), encoding='utf-8')
                    marker = {
                        'schema': 'viewpoint-maintenance-v1',
                        'phase': 'REQUESTED',
                        'state': marker_state,
                        'request_id': request_id,
                        'collector_process_id': 123,
                    }
                    write_maintenance_marker(folder, marker)
                    state = {
                        'schema': 'viewpoint-supervisor-state-v1',
                        'date_sast': NOW.astimezone(SAST).date().isoformat(),
                        'attempts': MAX_START_ATTEMPTS_PER_DAY,
                        'maintenance_restarts_today': 1,
                        'maintenance_request_id': (request_id if request_matches else 'b' * 32),
                        'last_start_at_utc': (NOW - timedelta(hours=1)).isoformat(),
                    }
                    state_path = folder / 'viewpoint-supervisor-state.json'
                    state_path.write_text(json.dumps(state), encoding='utf-8')
                    launches = []
                    event = run_once(
                        root, now=NOW, owner_probe=lambda _path: 'FREE',
                        browser_probe=lambda _profile: 'NONE',
                        launcher=lambda *_: launches.append(456) or 456,
                    )
                    if request_matches:
                        self.assertTrue(_planned_maintenance_release_confirmed(
                            marker, lifecycle, state))
                        self.assertEqual(event['state'], 'START_REQUIRED')
                        self.assertTrue(event['maintenance_restart'])
                        self.assertEqual(event['launched_process_id'], 456)
                        self.assertEqual(len(launches), 1)
                        updated = json.loads(state_path.read_text(encoding='utf-8'))
                        self.assertEqual(updated['attempts'], MAX_START_ATTEMPTS_PER_DAY)
                        self.assertEqual(updated['maintenance_restarts_today'], 1)
                        self.assertEqual(
                            read_maintenance_marker(folder)['phase'], 'RESTARTING')
                    else:
                        self.assertFalse(_planned_maintenance_release_confirmed(
                            marker, lifecycle, state))
                        self.assertEqual(event['state'], 'MAINTENANCE_RELEASE_UNCONFIRMED')
                        self.assertEqual(launches, [])

    def test_matching_clean_release_accepts_only_recoverable_restore_timeout(self):
        for error_type in ('TimeoutError', 'TargetClosedError'):
            with self.subTest(error_type=error_type), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                folder = root / 'runtime/local-swing-data/strategy-radar'
                (folder / 'viewpoint-requests').mkdir(parents=True)
                request_id = 'c' * 32
                lifecycle = {
                    'schema': 'viewpoint-collector-lifecycle-v1',
                    'state': 'EXITED',
                    'stage': 'serve restored ViewPoint chart requests',
                    'started_at_utc': (NOW - timedelta(minutes=4)).isoformat(),
                    'process_id': 456,
                    'broker_authentication_state': 'VIEWPOINT_PANEL_VERIFIED_AT_STARTUP',
                    'exit_code': 0,
                    'error_type': error_type,
                    'exit_reason': 'COLLECTOR_STOPPED_CLEANLY',
                }
                (folder / 'viewpoint-collector-lifecycle.json').write_text(
                    json.dumps(lifecycle), encoding='utf-8')
                write_maintenance_marker(folder, {
                    'schema': 'viewpoint-maintenance-v1',
                    'phase': 'REQUESTED',
                    'state': 'RELEASE_TIMEOUT',
                    'request_id': request_id,
                    'collector_process_id': 456,
                })
                state_path = folder / 'viewpoint-supervisor-state.json'
                state_path.write_text(json.dumps({
                    'schema': 'viewpoint-supervisor-state-v1',
                    'date_sast': NOW.astimezone(SAST).date().isoformat(),
                    'attempts': MAX_START_ATTEMPTS_PER_DAY,
                    'maintenance_restarts_today': 1,
                    'maintenance_request_id': request_id,
                    'last_start_at_utc': (NOW - timedelta(minutes=4)).isoformat(),
                }), encoding='utf-8')
                launches = []
                confirmed = _planned_maintenance_release_confirmed(
                    read_maintenance_marker(folder), lifecycle,
                    json.loads(state_path.read_text(encoding='utf-8')))

                event = run_once(
                    root, now=NOW, owner_probe=lambda _path: 'FREE',
                    browser_probe=lambda _profile: 'NONE',
                    launcher=lambda *_: launches.append(789) or 789,
                )

                if error_type == 'TimeoutError':
                    self.assertTrue(confirmed)
                    self.assertEqual(event['state'], 'START_REQUIRED')
                    self.assertEqual(launches, [789])
                    updated = json.loads(state_path.read_text(encoding='utf-8'))
                    self.assertEqual(updated['attempts'], MAX_START_ATTEMPTS_PER_DAY)
                    self.assertEqual(updated['maintenance_restarts_today'], 1)
                else:
                    self.assertFalse(confirmed)
                    self.assertEqual(event['state'], 'MAINTENANCE_RELEASE_UNCONFIRMED')
                    self.assertEqual(launches, [])

    def test_maintenance_restart_bootstraps_verified_legacy_owner_release(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            folder = root / 'runtime/local-swing-data/strategy-radar'
            queue = folder / 'viewpoint-requests'
            queue.mkdir(parents=True)
            now = datetime.now(timezone.utc)
            old_start = now - timedelta(hours=2)
            _record_collector_lifecycle(
                folder, state='EXITED', stage='serve chart requests',
                started_at_utc=old_start.isoformat(),
                broker_authentication_state='VIEWPOINT_PANEL_VERIFIED_AT_STARTUP',
                exit_code=1, exit_reason='SETUP_INCOMPLETE',
            )
            lifecycle_path = folder / 'viewpoint-collector-lifecycle.json'
            lifecycle = json.loads(lifecycle_path.read_text(encoding='utf-8'))
            lifecycle['process_id'] = 123
            lifecycle_path.write_text(json.dumps(lifecycle), encoding='utf-8')
            state_path = folder / 'viewpoint-supervisor-state.json'
            state_path.write_text(json.dumps({
                'schema': 'viewpoint-supervisor-state-v1',
                'date_sast': now.astimezone(SAST).date().isoformat(),
                'attempts': 1,
                'last_start_at_utc': (now - timedelta(hours=1)).isoformat(),
            }), encoding='utf-8')
            owner_calls = []
            launches = []

            def owner_probe(_lock_path):
                owner_calls.append(True)
                return 'RUNNING' if len(owner_calls) >= 3 else 'FREE'

            def launcher(_root, _log):
                launches.append(True)
                marker = read_maintenance_marker(folder)
                self.assertEqual(marker['phase'], 'RESTARTING')
                self.assertEqual(marker['state'], 'RESTARTING')
                _record_collector_lifecycle(
                    folder, state='PANEL_VERIFIED', stage='serve chart requests',
                    started_at_utc=datetime.now(timezone.utc).isoformat(),
                    broker_authentication_state='VIEWPOINT_PANEL_VERIFIED_AT_STARTUP',
                )
                lifecycle = json.loads(lifecycle_path.read_text(encoding='utf-8'))
                lifecycle['process_id'] = 456
                lifecycle_path.write_text(json.dumps(lifecycle), encoding='utf-8')
                heartbeat = queue / 'heartbeat'
                heartbeat.write_text('collector-owned', encoding='utf-8')
                os.utime(heartbeat, None)
                return 789

            result = request_maintenance_restart(
                root,
                owner_probe=owner_probe,
                browser_probe=lambda _profile: 'NONE',
                launcher=launcher,
                process_probe=lambda pid: (
                    'PROCESS_NOT_FOUND' if pid == 123
                    else 'COLLECTOR_PROCESS_VERIFIED'
                ),
                wait=lambda _seconds: None,
            )
            self.assertEqual(result['state'], 'MAINTENANCE_RESTART_VERIFIED')
            self.assertEqual(result['process_id'], 456)
            self.assertEqual(len(launches), 1)

    def test_maintenance_restart_daily_quota_preserves_running_owner(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            folder = root / 'runtime/local-swing-data/strategy-radar'
            queue = folder / 'viewpoint-requests'
            queue.mkdir(parents=True)
            heartbeat = queue / 'heartbeat'
            heartbeat.write_text('collector-owned', encoding='utf-8')
            now = datetime.now(timezone.utc)
            os.utime(heartbeat, (now.timestamp(), now.timestamp()))
            _record_collector_lifecycle(
                folder, state='PANEL_VERIFIED', stage='serve chart requests',
                started_at_utc=(now - timedelta(hours=1)).isoformat(),
                broker_authentication_state='VIEWPOINT_PANEL_VERIFIED_AT_STARTUP',
            )
            lifecycle_path = folder / 'viewpoint-collector-lifecycle.json'
            lifecycle = json.loads(lifecycle_path.read_text(encoding='utf-8'))
            lifecycle['process_id'] = 123
            lifecycle_path.write_text(json.dumps(lifecycle), encoding='utf-8')
            state_path = folder / 'viewpoint-supervisor-state.json'
            state_path.write_text(json.dumps({
                'schema': 'viewpoint-supervisor-state-v1',
                'date_sast': now.astimezone(SAST).date().isoformat(),
                'attempts': MAX_START_ATTEMPTS_PER_DAY,
                'maintenance_restarts_today': 1,
                'last_start_at_utc': (now - timedelta(hours=1)).isoformat(),
            }), encoding='utf-8')
            launches = []
            result = request_maintenance_restart(
                root,
                owner_probe=lambda _path: 'RUNNING',
                browser_probe=lambda _profile: 'NONE',
                launcher=lambda *_: launches.append(True),
                process_probe=lambda _pid: 'COLLECTOR_PROCESS_VERIFIED',
            )
            self.assertEqual(result['state'], 'DAILY_MAINTENANCE_RESTART_LIMIT')
            self.assertEqual(launches, [])
            self.assertIsNone(read_maintenance_marker(folder))

    def test_maintenance_restart_rejects_unverified_legacy_release_or_pending_request(self):
        for pending_request in (False, True):
            with self.subTest(pending_request=pending_request):
                with tempfile.TemporaryDirectory() as temporary:
                    root = Path(temporary)
                    folder = root / 'runtime/local-swing-data/strategy-radar'
                    queue = folder / 'viewpoint-requests'
                    queue.mkdir(parents=True)
                    now = datetime.now(timezone.utc)
                    _record_collector_lifecycle(
                        folder, state='EXITED', stage='serve chart requests',
                        started_at_utc=(now - timedelta(hours=2)).isoformat(),
                        broker_authentication_state='VIEWPOINT_PANEL_VERIFIED_AT_STARTUP',
                        exit_code=1,
                        exit_reason=('SETUP_INCOMPLETE' if pending_request else 'OTHER'),
                    )
                    lifecycle_path = folder / 'viewpoint-collector-lifecycle.json'
                    lifecycle = json.loads(lifecycle_path.read_text(encoding='utf-8'))
                    lifecycle['process_id'] = 123
                    lifecycle_path.write_text(json.dumps(lifecycle), encoding='utf-8')
                    if pending_request:
                        (queue / ('a' * 32 + '.json')).write_text('{}', encoding='utf-8')
                    launches = []
                    result = request_maintenance_restart(
                        root,
                        owner_probe=lambda _path: 'FREE',
                        browser_probe=lambda _profile: 'NONE',
                        launcher=lambda *_: launches.append(True),
                        process_probe=lambda _pid: 'PROCESS_NOT_FOUND',
                        wait=lambda _seconds: None,
                    )
                    self.assertEqual(result['state'], 'LEGACY_OWNER_RELEASE_NOT_VERIFIED')
                    self.assertEqual(launches, [])

    def test_maintenance_request_stops_at_bounded_timeout_without_force(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            folder = root / 'runtime/local-swing-data/strategy-radar'
            queue = folder / 'viewpoint-requests'
            queue.mkdir(parents=True)
            heartbeat = queue / 'heartbeat'
            heartbeat.write_text('collector-owned', encoding='utf-8')
            now = datetime.now(timezone.utc)
            os.utime(heartbeat, (now.timestamp(), now.timestamp()))
            _record_collector_lifecycle(
                folder, state='PANEL_VERIFIED', stage='serve chart requests',
                started_at_utc=now.isoformat(),
                broker_authentication_state='VIEWPOINT_PANEL_VERIFIED_AT_STARTUP',
            )
            lifecycle_path = folder / 'viewpoint-collector-lifecycle.json'
            lifecycle = json.loads(lifecycle_path.read_text(encoding='utf-8'))
            lifecycle['process_id'] = 123
            lifecycle_path.write_text(json.dumps(lifecycle), encoding='utf-8')
            result = request_maintenance_restart(
                root, drain_timeout_seconds=0,
                owner_probe=lambda _path: 'RUNNING',
                process_probe=lambda _pid: 'COLLECTOR_PROCESS_VERIFIED',
                wait=lambda _seconds: None,
                launcher=lambda *_: self.fail('must not launch over a running owner'),
            )
            self.assertEqual(result['state'], 'MAINTENANCE_RELEASE_TIMEOUT')
            self.assertEqual(read_maintenance_marker(folder)['phase'], 'REQUESTED')

    def test_collector_releases_owner_only_after_maintenance_marker(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary) / 'runtime/local-swing-data/strategy-radar'
            folder.mkdir(parents=True)
            write_maintenance_marker(folder, {
                'schema': 'viewpoint-maintenance-v1',
                'phase': 'REQUESTED',
                'state': 'REQUESTED',
            })
            collector = ViewPointCollector(SimpleNamespace(root=folder, folder=folder))
            result = collector.serve(SimpleNamespace(pages=[object()]))
            self.assertEqual(result, 'MAINTENANCE_REQUESTED')
            marker = read_maintenance_marker(folder)
            self.assertEqual(marker['state'], 'RELEASED')
            self.assertTrue(marker.get('released_at_utc'))

    def test_unavailable_browser_probe_fails_closed_without_consuming_attempt(self):
        with tempfile.TemporaryDirectory() as temporary:
            event = self.run_supervisor(
                Path(temporary), browser_state='UNAVAILABLE',
            )
            self.assertEqual(event['state'], 'BROWSER_STATE_UNAVAILABLE')
            state_path = (Path(temporary) / 'runtime/local-swing-data/strategy-radar'
                          / 'viewpoint-supervisor-state.json')
            state = json.loads(state_path.read_text(encoding='utf-8'))
            self.assertEqual(state['attempts'], 0)

    def test_unverified_viewpoint_start_is_not_retried_until_next_sast_day(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.run_supervisor(root)
            folder = root / 'runtime/local-swing-data/strategy-radar'
            lifecycle = folder / 'viewpoint-collector-lifecycle.json'
            lifecycle.write_text(json.dumps({
                'state': 'EXITED',
                'started_at_utc': NOW.isoformat(),
                'exit_code': 1,
                'exit_reason': 'VIEWPOINT_PANEL_NOT_VERIFIED',
                'broker_authentication_state': 'UNVERIFIED',
            }), encoding='utf-8')
            launches = []
            same_day = self.run_supervisor(
                root, now=NOW + timedelta(minutes=31),
                launcher=lambda *_: launches.append(True),
            )
            self.assertEqual(same_day['state'], 'VIEWPOINT_PANEL_NOT_VERIFIED')
            self.assertEqual(launches, [])
            next_day = self.run_supervisor(
                root, now=NOW + timedelta(days=1),
                launcher=lambda *_: launches.append(True) or 23456,
            )
            self.assertEqual(next_day['state'], 'START_REQUIRED')
            self.assertEqual(launches, [True])

    def test_supervisor_reports_authentication_only_for_confirmed_login_state(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.run_supervisor(root)
            folder = root / 'runtime/local-swing-data/strategy-radar'
            lifecycle = folder / 'viewpoint-collector-lifecycle.json'
            lifecycle.write_text(json.dumps({
                'state': 'EXITED',
                'started_at_utc': NOW.isoformat(),
                'exit_code': 1,
                'exit_reason': 'AUTHENTICATION_PENDING_WINDOW_ENDED',
                'broker_authentication_state': 'AUTHENTICATION_REQUIRED',
            }), encoding='utf-8')
            event = self.run_supervisor(
                root, now=NOW + timedelta(minutes=31),
                launcher=lambda *_: self.fail('confirmed authentication state must not relaunch'),
            )
            self.assertEqual(event['state'], 'AUTHENTICATION_REQUIRED')

    def test_bounded_retry_and_clean_exit_do_not_restart(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.assertEqual(self.run_supervisor(root)['state'], 'START_REQUIRED')
            folder = root / 'runtime/local-swing-data/strategy-radar'
            lifecycle = folder / 'viewpoint-collector-lifecycle.json'
            lifecycle.write_text(json.dumps({
                'state': 'EXITED',
                'started_at_utc': NOW.isoformat(),
                'exit_code': 1,
                'broker_authentication_state': 'UNVERIFIED',
            }), encoding='utf-8')
            self.assertEqual(
                self.run_supervisor(root, now=NOW + timedelta(minutes=29))['state'],
                'RESTART_COOLDOWN',
            )
            retry = self.run_supervisor(root, now=NOW + timedelta(minutes=30))
            self.assertEqual(retry['state'], 'START_REQUIRED')
            self.assertEqual(retry['launched_process_id'], 12345)
            lifecycle.write_text(json.dumps({
                'state': 'EXITED',
                'started_at_utc': NOW.isoformat(),
                'exit_code': 0,
                'broker_authentication_state': 'VIEWPOINT_PANEL_VERIFIED_AT_STARTUP',
            }), encoding='utf-8')
            clean = self.run_supervisor(root, now=NOW + timedelta(minutes=61))
            self.assertEqual(clean['state'], 'DAILY_ATTEMPT_LIMIT')

    def test_clean_exit_after_first_start_is_not_restarted(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.run_supervisor(root)
            folder = root / 'runtime/local-swing-data/strategy-radar'
            (folder / 'viewpoint-collector-lifecycle.json').write_text(json.dumps({
                'state': 'EXITED',
                'started_at_utc': NOW.isoformat(),
                'exit_code': 0,
                'broker_authentication_state': 'VIEWPOINT_PANEL_VERIFIED_AT_STARTUP',
            }), encoding='utf-8')
            result = self.run_supervisor(root, now=NOW + timedelta(minutes=31))
            self.assertEqual(result['state'], 'CLEAN_EXIT_NO_RESTART')

    def test_real_owner_lock_probe_recognizes_other_process(self):
        with tempfile.TemporaryDirectory() as temporary:
            lock_path = Path(temporary) / 'collector.lock'
            script = (
                'import sys,time\n'
                'from pathlib import Path\n'
                f'sys.path.insert(0, {str(ROOT)!r})\n'
                'from scripts.local_runtime import process_lock\n'
                'with process_lock(Path(sys.argv[1])):\n'
                ' print("LOCKED", flush=True)\n'
                ' time.sleep(2)\n'
            )
            process = subprocess.Popen(
                [sys.executable, '-c', script, str(lock_path)],
                cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            )
            try:
                line = process.stdout.readline().strip()
                if line != 'LOCKED':
                    process.wait(timeout=5)
                    self.fail(f'Lock owner failed: {process.stderr.read()}')
                self.assertEqual(_collector_owner_state(lock_path), 'RUNNING')
            finally:
                process.wait(timeout=5)
            self.assertEqual(process.returncode, 0)

    def test_invalid_supervisor_state_fails_closed(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            folder = root / 'runtime/local-swing-data/strategy-radar'
            folder.mkdir(parents=True)
            (folder / 'viewpoint-supervisor-state.json').write_text('{', encoding='utf-8')
            event = self.run_supervisor(root)
            self.assertEqual(event['state'], 'SUPERVISOR_STATE_INVALID')
            self.assertEqual(event['error_type'], 'JSONDecodeError')


if __name__ == '__main__':
    unittest.main()
