"""Bounded Windows startup and recovery for the existing ViewPoint owner."""

from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from zoneinfo import ZoneInfo

from application.opportunities.ost_data import atomic_json
from scripts.local_runtime import process_lock


ROOT = Path(__file__).resolve().parents[2]
TASK_NAME = 'JSE ViewPoint Collector Supervisor'
HEARTBEAT_STALE_SECONDS = 180
STARTUP_GRACE_SECONDS = 600
RESTART_COOLDOWN_SECONDS = 1800
MAX_START_ATTEMPTS_PER_DAY = 2
SAST = ZoneInfo('Africa/Johannesburg')


def heartbeat_state(path, now):
    if not path.is_file():
        return 'MISSING'
    age = now.timestamp() - path.stat().st_mtime
    if age < 0:
        return 'CLOCK_AHEAD'
    return 'FRESH' if age <= HEARTBEAT_STALE_SECONDS else 'STALE'


def _timestamp(value):
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(timezone.utc)


def _same_sast_day(value, now):
    started = _timestamp(value)
    return bool(started and started.astimezone(SAST).date()
                == now.astimezone(SAST).date())


def startup_decision(*, owner_state, browser_state, heartbeat, state, lifecycle, now):
    """Return a safe one-shot action; authentication is never inferred from a process."""
    if owner_state == 'RUNNING':
        return 'OWNER_RUNNING'
    if owner_state != 'FREE':
        return 'OWNER_LOCK_UNAVAILABLE'
    if browser_state in (None, 'UNAVAILABLE'):
        return 'BROWSER_STATE_UNAVAILABLE'
    if browser_state == 'DEDICATED_PROFILE_IN_USE':
        return 'DEDICATED_PROFILE_IN_USE'
    if browser_state == 'BROKER_SESSION_UNCERTAIN':
        return 'BROKER_SESSION_UNCERTAIN'

    if (lifecycle and lifecycle.get('state') == 'EXITED'
            and lifecycle.get('exit_reason') == 'VIEWPOINT_PANEL_NOT_VERIFIED'
            and _same_sast_day(lifecycle.get('started_at_utc'), now)):
        return 'AUTHENTICATION_OR_PANEL_UNVERIFIED'

    today = now.astimezone(SAST).date().isoformat()
    attempts = state['attempts'] if state.get('date_sast') == today else 0
    if attempts == 0:
        return 'START_REQUIRED'
    if attempts >= MAX_START_ATTEMPTS_PER_DAY:
        return 'DAILY_ATTEMPT_LIMIT'

    last_start = _timestamp(state.get('last_start_at_utc'))
    if last_start and (now.astimezone(timezone.utc) - last_start).total_seconds() < RESTART_COOLDOWN_SECONDS:
        return 'RESTART_COOLDOWN'

    if lifecycle and lifecycle.get('state') == 'EXITED' and lifecycle.get('exit_code') == 0:
        return 'CLEAN_EXIT_NO_RESTART'
    if lifecycle and lifecycle.get('state') == 'STARTING':
        started = _timestamp(lifecycle.get('started_at_utc'))
        if started and (now.astimezone(timezone.utc) - started).total_seconds() < STARTUP_GRACE_SECONDS:
            return 'START_PENDING'
    return 'START_REQUIRED'


def _collector_owner_state(lock_path):
    try:
        with process_lock(lock_path):
            return 'FREE'
    except OSError as exc:
        if exc.errno in (13, 35, 36, 11) or getattr(exc, 'winerror', None) in (32, 33, 36):
            return 'RUNNING'
        return 'UNAVAILABLE'


def _browser_process_state(profile, processes):
    """Classify only the collector profile and explicit broker-launched Edge windows."""
    profile_path = os.path.normcase(os.path.normpath(str(Path(profile).resolve())))
    broker_hosts = ('viewpoint.iress.co.za', 'securities.standardbank.co.za')
    broker_title_markers = ('viewpoint', 'online trading', 'standard bank ost')
    for process in processes:
        command_line = process.get('command_line')
        if isinstance(command_line, str):
            for match in re.finditer(
                    r'--user-data-dir(?:=|\s+)(?:"([^"]+)"|(\S+))',
                    command_line, flags=re.IGNORECASE):
                process_profile = match.group(1) or match.group(2)
                if os.path.normcase(os.path.normpath(process_profile)) == profile_path:
                    return 'DEDICATED_PROFILE_IN_USE'
        title = process.get('window_title')
        if (isinstance(command_line, str)
                and any(host in command_line.lower() for host in broker_hosts)):
            return 'BROKER_SESSION_UNCERTAIN'
        if (isinstance(title, str)
                and any(marker in title.lower() for marker in broker_title_markers)):
            return 'BROKER_SESSION_UNCERTAIN'
    return 'UNRELATED_EDGE_PRESENT' if processes else 'NONE'


def _browser_process_state_for_profile(profile):
    """Inspect Edge process identity without blocking on unrelated browser use."""
    if os.name != 'nt':
        return 'UNAVAILABLE'
    powershell = shutil.which('powershell.exe')
    if not powershell:
        raise OSError('POWERSHELL_UNAVAILABLE')
    script = (
        "$ErrorActionPreference = 'Stop'; "
        "$titles = @{}; "
        "Get-Process -Name msedge -ErrorAction SilentlyContinue | "
        "ForEach-Object { if ($_.MainWindowTitle) { "
        "$titles[[string]$_.Id] = $_.MainWindowTitle } }; "
        "$items = @(Get-CimInstance Win32_Process -Filter \"Name='msedge.exe'\" | "
        "ForEach-Object { [pscustomobject]@{ process_id=$_.ProcessId; "
        "command_line=$_.CommandLine; "
        "window_title=$titles[[string]$_.ProcessId] } }); "
        "ConvertTo-Json -InputObject $items -Compress"
    )
    result = subprocess.run(
        [powershell, '-NoProfile', '-Command', script],
        stdin=subprocess.DEVNULL, capture_output=True, text=True,
        encoding='utf-8', errors='replace', timeout=10, check=False,
    )
    if result.returncode:
        raise RuntimeError('EDGE_PROCESS_PROBE_FAILED')
    output = result.stdout.strip()
    processes = json.loads(output) if output else []
    if isinstance(processes, dict):
        processes = [processes]
    if not isinstance(processes, list):
        raise ValueError('Edge process probe returned an invalid shape')
    return _browser_process_state(profile, processes)


def _read_json(path):
    if not path.is_file():
        return None
    value = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(value, dict):
        raise ValueError('Supervisor state must be an object')
    return value


def _write_event(folder, event):
    event_path = folder / 'viewpoint-supervisor.jsonl'
    with event_path.open('a', encoding='utf-8') as handle:
        handle.write(json.dumps(event, sort_keys=True, allow_nan=False) + '\n')


def _launch_setup(root, log_path):
    powershell = shutil.which('powershell.exe')
    if not powershell:
        raise OSError('POWERSHELL_UNAVAILABLE')
    setup_script = root / 'scripts' / 'setup_viewpoint_collector.ps1'
    if not setup_script.is_file():
        raise FileNotFoundError('VIEWPOINT_SETUP_SCRIPT_MISSING')
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_handle = log_path.open('ab')
    try:
        flags = getattr(subprocess, 'CREATE_NEW_CONSOLE', 0) if os.name == 'nt' else 0
        process = subprocess.Popen(
            [powershell, '-NoProfile', '-ExecutionPolicy', 'Bypass',
             '-File', str(setup_script)],
            cwd=str(root), stdin=subprocess.DEVNULL,
            stdout=log_handle, stderr=subprocess.STDOUT,
            creationflags=flags,
        )
    finally:
        log_handle.close()
    return process.pid


def _supervise(root, now, owner_probe, browser_probe, launcher):
    folder = root / 'runtime' / 'local-swing-data' / 'strategy-radar'
    folder.mkdir(parents=True, exist_ok=True)
    state_path = folder / 'viewpoint-supervisor-state.json'
    lifecycle_path = folder / 'viewpoint-collector-lifecycle.json'
    heartbeat_path = folder / 'viewpoint-requests' / 'heartbeat'
    try:
        state = _read_json(state_path) or {'schema': 'viewpoint-supervisor-state-v1',
                                          'date_sast': None, 'attempts': 0}
        lifecycle = _read_json(lifecycle_path)
    except (OSError, ValueError, TypeError) as exc:
        event = {
            'schema': 'viewpoint-supervisor-event-v1',
            'checked_at_utc': now.astimezone(timezone.utc).isoformat(),
            'state': 'SUPERVISOR_STATE_INVALID',
            'error_type': type(exc).__name__,
            'broker_authentication_state': 'UNVERIFIED',
        }
        _write_event(folder, event)
        return event
    if (state.get('schema') != 'viewpoint-supervisor-state-v1'
            or type(state.get('attempts')) is not int or state['attempts'] < 0):
        event = {
            'schema': 'viewpoint-supervisor-event-v1',
            'checked_at_utc': now.astimezone(timezone.utc).isoformat(),
            'state': 'SUPERVISOR_STATE_INVALID',
            'error_type': 'ValueError',
            'broker_authentication_state': 'UNVERIFIED',
        }
        _write_event(folder, event)
        return event
    owner_state = owner_probe(folder / 'viewpoint-collector.lock')
    heartbeat = heartbeat_state(heartbeat_path, now)
    browser_state = None
    browser_error = None
    if owner_state == 'FREE':
        try:
            browser_state = browser_probe(
                root / 'runtime' / 'local-swing-data' / 'strategy-radar'
                / 'viewpoint-edge-profile')
        except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
            browser_error = type(exc).__name__

    action = startup_decision(
        owner_state=owner_state, browser_state=browser_state, heartbeat=heartbeat,
        state=state, lifecycle=lifecycle, now=now,
    )
    event = {
        'schema': 'viewpoint-supervisor-event-v1',
        'checked_at_utc': now.astimezone(timezone.utc).isoformat(),
        'state': action,
        'collector_owner': owner_state,
        'heartbeat': heartbeat,
        'broker_authentication_state': (
            (lifecycle or {}).get('broker_authentication_state', 'UNVERIFIED')
        ),
        'edge_state': browser_state or 'UNAVAILABLE',
        'browser_probe_error_type': browser_error,
        'broker_session_state': (
            'UNVERIFIED' if browser_state == 'BROKER_SESSION_UNCERTAIN'
            else 'NOT_INFERRED'
        ),
    }

    today = now.astimezone(SAST).date().isoformat()
    if state.get('date_sast') != today:
        state = {'schema': 'viewpoint-supervisor-state-v1',
                 'date_sast': today, 'attempts': 0}
    state['last_checked_at_utc'] = event['checked_at_utc']
    state['last_state'] = action

    if action == 'START_REQUIRED':
        state['attempts'] += 1
        state['last_start_at_utc'] = event['checked_at_utc']
        state['last_start_process_id'] = None
        atomic_json(state_path, state)
        try:
            process_id = launcher(root, folder / 'viewpoint-collector-startup.log')
        except (OSError, subprocess.SubprocessError) as exc:
            state['last_state'] = 'START_FAILED'
            event['state'] = 'START_FAILED'
            event['error_type'] = type(exc).__name__
            atomic_json(state_path, state)
            _write_event(folder, event)
            return event
        state['last_start_process_id'] = process_id
        event['launched_process_id'] = process_id
    atomic_json(state_path, state)
    _write_event(folder, event)
    return event


def run_once(root=ROOT, *, now=None, owner_probe=None, browser_probe=None, launcher=None):
    root = Path(root).resolve()
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError('Supervisor clock must be timezone-aware')
    folder = root / 'runtime' / 'local-swing-data' / 'strategy-radar'
    folder.mkdir(parents=True, exist_ok=True)
    try:
        with process_lock(folder / 'viewpoint-supervisor.lock'):
            return _supervise(
                root, now, owner_probe or _collector_owner_state,
                browser_probe or _browser_process_state_for_profile,
                launcher or _launch_setup,
            )
    except OSError as exc:
        return {'state': 'SUPERVISOR_LOCK_UNAVAILABLE',
                'checked_at_utc': now.astimezone(timezone.utc).isoformat(),
                'error_type': type(exc).__name__}


def main():
    result = run_once()
    print(json.dumps(result, sort_keys=True))
    return 2 if result['state'] == 'START_FAILED' else 0


if __name__ == '__main__':
    raise SystemExit(main())
