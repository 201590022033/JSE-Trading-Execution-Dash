import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

from application.strategy_radar.viewpoint_collector import (
    _isolated_futures_store_path,
    _record_collector_lifecycle,
)
from application.strategy_radar.viewpoint_export_coord import automatic_futures_slot
from application.strategy_radar.viewpoint_supervisor import (
    _collector_owner_state,
    run_once,
)


UTC = timezone.utc
SAST = timezone(timedelta(hours=2))
ROOT = Path(__file__).resolve().parent
NOW = datetime(2026, 12, 9, 6, 0, tzinfo=UTC)


def sast_time(hour, minute, second=0, day=9, year=2026):
    return datetime(year, 12, day, hour, minute, second, tzinfo=SAST).astimezone(UTC)


class FuturesRecoveryTests(unittest.TestCase):
    def test_derivatives_completed_bar_window_and_unknown_calendar(self):
        self.assertIsNone(automatic_futures_slot(sast_time(8, 35, 19)))
        self.assertEqual(
            automatic_futures_slot(sast_time(8, 35, 20)),
            'bar:2026-12-09T06:30:00+00:00',
        )
        self.assertEqual(
            automatic_futures_slot(sast_time(17, 30, 20)),
            'bar:2026-12-09T15:25:00+00:00',
        )
        self.assertEqual(
            automatic_futures_slot(sast_time(17, 30, 21)),
            'bar:2026-12-09T15:25:00+00:00',
        )
        self.assertIsNone(automatic_futures_slot(sast_time(9, 0, day=12)))
        self.assertIsNone(automatic_futures_slot(sast_time(17, 35, 20)))
        self.assertIsNone(automatic_futures_slot(sast_time(9, 0, day=4, year=2027)))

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


class CollectorSupervisorTests(unittest.TestCase):
    def run_supervisor(self, root, now=NOW, *, owner='FREE', edge=False, launcher=None):
        return run_once(
            root, now=now,
            owner_probe=lambda _path: owner,
            edge_probe=lambda: edge,
            launcher=launcher or (lambda _root, _log: 12345),
        )

    def test_starts_once_when_no_owner_or_edge_session_exists(self):
        with tempfile.TemporaryDirectory() as temporary:
            launches = []
            event = self.run_supervisor(
                Path(temporary),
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

    def test_personal_edge_session_blocks_start_without_consuming_attempt(self):
        with tempfile.TemporaryDirectory() as temporary:
            event = self.run_supervisor(Path(temporary), edge=True)
            self.assertEqual(event['state'], 'EDGE_SESSION_ACTIVE')
            state_path = (Path(temporary) / 'runtime/local-swing-data/strategy-radar'
                          / 'viewpoint-supervisor-state.json')
            state = json.loads(state_path.read_text(encoding='utf-8'))
            self.assertEqual(state['attempts'], 0)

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
