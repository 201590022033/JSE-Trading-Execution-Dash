"""Bounded Windows startup and recovery for the existing ViewPoint owner."""

from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from time import monotonic, sleep
from zoneinfo import ZoneInfo

from application.opportunities.ost_data import atomic_json
from scripts.local_runtime import process_lock
from .viewpoint_maintenance import (
    read_maintenance_marker,
    request_admission_lock,
    write_maintenance_marker,
)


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


def startup_decision(*, owner_state, browser_state, heartbeat, state, lifecycle, now,
                     maintenance_phase=None, maintenance_release_confirmed=False):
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

    maintenance_released = bool(
        maintenance_phase == 'REQUESTED' and lifecycle
        and lifecycle.get('state') == 'EXITED'
        and (lifecycle.get('exit_reason') == 'MAINTENANCE_REQUESTED'
             or maintenance_release_confirmed)
    )
    if maintenance_phase == 'REQUESTED' and not maintenance_released:
        return 'MAINTENANCE_RELEASE_UNCONFIRMED'

    if (lifecycle and lifecycle.get('state') == 'EXITED'
            and lifecycle.get('exit_reason') == 'VIEWPOINT_PANEL_NOT_VERIFIED'
            and _same_sast_day(lifecycle.get('started_at_utc'), now)):
        return 'AUTHENTICATION_OR_PANEL_UNVERIFIED'

    if (lifecycle and lifecycle.get('state') == 'EXITED'
            and lifecycle.get('exit_reason') == 'SETUP_INCOMPLETE'
            and lifecycle.get('error_type') is None
            and lifecycle.get('broker_authentication_state')
            == 'VIEWPOINT_PANEL_VERIFIED_AT_STARTUP'
            and not maintenance_released):
        return 'LEGACY_OWNER_RELEASE_REQUIRES_MAINTENANCE'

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
        if maintenance_phase == 'RESTARTING' or maintenance_released:
            return 'START_REQUIRED'
        return 'CLEAN_EXIT_NO_RESTART'
    if lifecycle and lifecycle.get('state') == 'STARTING':
        started = _timestamp(lifecycle.get('started_at_utc'))
        if started and (now.astimezone(timezone.utc) - started).total_seconds() < STARTUP_GRACE_SECONDS:
            return 'START_PENDING'
    if maintenance_phase == 'RESTARTING' or maintenance_released:
        return 'START_REQUIRED'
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


def _collector_process_identity(process_id):
    """Verify the lifecycle PID is the expected Python collector module."""
    if os.name != 'nt' or type(process_id) is not int or process_id <= 0:
        return 'UNAVAILABLE'
    powershell = shutil.which('powershell.exe')
    if not powershell:
        return 'UNAVAILABLE'
    script = (
        "$ErrorActionPreference = 'Stop'; "
        "$item = Get-CimInstance Win32_Process -Filter "
        f"\"ProcessId={process_id}\"; "
        "if ($item) { [pscustomobject]@{name=$item.Name; "
        "command_line=$item.CommandLine} | ConvertTo-Json -Compress }"
    )
    result = subprocess.run(
        [powershell, '-NoProfile', '-Command', script],
        stdin=subprocess.DEVNULL, capture_output=True, text=True,
        encoding='utf-8', errors='replace', timeout=10, check=False,
    )
    if result.returncode:
        return 'UNAVAILABLE'
    output = result.stdout.strip()
    if not output:
        return 'PROCESS_NOT_FOUND'
    try:
        process = json.loads(output)
    except ValueError:
        return 'UNAVAILABLE'
    name = process.get('name', '').casefold()
    command_line = process.get('command_line', '')
    if (name in {'python.exe', 'pythonw.exe'}
            and isinstance(command_line, str)
            and 'application.strategy_radar.viewpoint_collector' in command_line):
        return 'COLLECTOR_PROCESS_VERIFIED'
    return 'PROCESS_IDENTITY_MISMATCH'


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
        flags = _setup_creation_flags()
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


def _setup_creation_flags():
    """Keep the redirected setup helper out of the user's visible desktop."""
    return getattr(subprocess, 'CREATE_NO_WINDOW', 0) if os.name == 'nt' else 0


def supervisor_exit_code(result):
    """Expose blocked and failed runs to Task Scheduler instead of returning success."""
    state = result.get('state') if isinstance(result, dict) else None
    failed_states = {
        'START_FAILED',
        'SUPERVISOR_STATE_INVALID',
        'SUPERVISOR_LOCK_UNAVAILABLE',
        'OWNER_LOCK_UNAVAILABLE',
        'BROWSER_STATE_UNAVAILABLE',
        'DEDICATED_PROFILE_IN_USE',
        'BROKER_SESSION_UNCERTAIN',
        'AUTHENTICATION_OR_PANEL_UNVERIFIED',
        'MAINTENANCE_RELEASE_UNCONFIRMED',
        'DAILY_ATTEMPT_LIMIT',
    }
    return 2 if state in failed_states else 0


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
        maintenance = read_maintenance_marker(folder)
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
        maintenance_phase=maintenance.get('phase') if maintenance else None,
        maintenance_release_confirmed=bool(
            maintenance and maintenance.get('state') == 'LEGACY_OWNER_RELEASED'
            and lifecycle and type(lifecycle.get('process_id')) is int
            and lifecycle.get('process_id') > 0
            and maintenance.get('collector_process_id') == lifecycle.get('process_id')
            and lifecycle.get('state') == 'EXITED'
            and lifecycle.get('exit_code') == 1
            and lifecycle.get('exit_reason') == 'SETUP_INCOMPLETE'
            and lifecycle.get('error_type') is None
            and str(lifecycle.get('stage', '')).startswith('serve')
            and lifecycle.get('broker_authentication_state')
            == 'VIEWPOINT_PANEL_VERIFIED_AT_STARTUP'
        ),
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
        'maintenance_phase': maintenance.get('phase') if maintenance else None,
    }

    today = now.astimezone(SAST).date().isoformat()
    if state.get('date_sast') != today:
        state = {'schema': 'viewpoint-supervisor-state-v1',
                 'date_sast': today, 'attempts': 0}
    state['last_checked_at_utc'] = event['checked_at_utc']
    state['last_state'] = action

    if action == 'START_REQUIRED':
        maintenance_restart = bool(
            maintenance and maintenance.get('phase') in {'REQUESTED', 'RESTARTING'}
        )
        if maintenance_restart:
            maintenance.update(
                phase='RESTARTING',
                state='RESTARTING',
                restart_started_at_utc=event['checked_at_utc'],
            )
            write_maintenance_marker(folder, maintenance)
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
            if maintenance_restart:
                maintenance.update(
                    phase='START_FAILED',
                    state='SUPERVISOR_LAUNCH_FAILED',
                    failed_at_utc=event['checked_at_utc'],
                )
                write_maintenance_marker(folder, maintenance)
            atomic_json(state_path, state)
            _write_event(folder, event)
            return event
        state['last_start_process_id'] = process_id
        event['launched_process_id'] = process_id
        event['maintenance_restart'] = maintenance_restart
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


def _legacy_owner_release_verified(folder, lifecycle, process_probe, now):
    if (not lifecycle or lifecycle.get('state') != 'EXITED'
        or lifecycle.get('exit_reason') != 'SETUP_INCOMPLETE'
        or lifecycle.get('exit_code') != 1
        or lifecycle.get('error_type') is not None
        or not str(lifecycle.get('stage', '')).startswith('serve')
        or lifecycle.get('broker_authentication_state')
        != 'VIEWPOINT_PANEL_VERIFIED_AT_STARTUP'
        or heartbeat_state(folder / 'viewpoint-requests' / 'heartbeat', now) != 'MISSING'
        or process_probe(lifecycle.get('process_id')) != 'PROCESS_NOT_FOUND'):
        return False
    queue = folder / 'viewpoint-requests'
    return not any(
        re.fullmatch(r'[0-9a-f]{32}\.json', path.name)
        and not path.with_suffix('.result').exists()
        for path in queue.glob('*.json')
    )


def request_maintenance_restart(root=ROOT, *, drain_timeout_seconds=120,
                                startup_timeout_seconds=60, owner_probe=None,
                                browser_probe=None, launcher=None,
                                process_probe=None, wait=sleep):
    """Drain the verified owner, then restart it once through the supervisor."""
    root = Path(root).resolve()
    if (not 0 <= drain_timeout_seconds <= 600
            or not 0 <= startup_timeout_seconds <= 180):
        raise ValueError('Maintenance timeouts are outside the allowed bounds')
    folder = root / 'runtime' / 'local-swing-data' / 'strategy-radar'
    folder.mkdir(parents=True, exist_ok=True)
    lock_path = folder / 'viewpoint-collector.lock'
    lifecycle_path = folder / 'viewpoint-collector-lifecycle.json'
    heartbeat_path = folder / 'viewpoint-requests' / 'heartbeat'
    state_path = folder / 'viewpoint-supervisor-state.json'
    current_time = datetime.now(timezone.utc)
    lifecycle = _read_json(lifecycle_path)
    owner_probe = owner_probe or _collector_owner_state
    process_probe = process_probe or _collector_process_identity
    owner_state = owner_probe(lock_path)
    if owner_state not in {'RUNNING', 'FREE'} or not lifecycle:
        return {'state': 'COLLECTOR_OWNER_NOT_VERIFIED'}
    if owner_state == 'RUNNING':
        if (lifecycle.get('state') != 'PANEL_VERIFIED'
                or heartbeat_state(heartbeat_path, current_time) != 'FRESH'):
            return {'state': 'COLLECTOR_OWNER_NOT_VERIFIED'}
        identity = process_probe(lifecycle.get('process_id'))
        if identity != 'COLLECTOR_PROCESS_VERIFIED':
            return {'state': 'COLLECTOR_PROCESS_IDENTITY_UNVERIFIED',
                    'process_identity': identity}
    elif not _legacy_owner_release_verified(
            folder, lifecycle, process_probe, current_time):
        return {'state': 'LEGACY_OWNER_RELEASE_NOT_VERIFIED'}
    try:
        state = _read_json(state_path) or {'date_sast': None, 'attempts': 0}
        existing = read_maintenance_marker(folder)
    except (OSError, ValueError, TypeError) as exc:
        return {'state': 'MAINTENANCE_STATE_INVALID', 'error_type': type(exc).__name__}
    if (not isinstance(state, dict) or type(state.get('attempts', 0)) is not int
            or state.get('attempts', 0) < 0):
        return {'state': 'MAINTENANCE_STATE_INVALID', 'error_type': 'ValueError'}
    resume_existing_legacy_request = bool(
        owner_state == 'FREE' and existing
        and existing.get('phase') == 'REQUESTED'
        and existing.get('state') in {'REQUESTED', 'RELEASE_TIMEOUT'}
        and existing.get('collector_process_id') == lifecycle.get('process_id')
    )
    if (existing and existing.get('phase') in {'REQUESTED', 'RESTARTING'}
            and not resume_existing_legacy_request):
        return {'state': 'MAINTENANCE_ALREADY_ACTIVE',
                'phase': existing.get('phase')}
    today = current_time.astimezone(SAST).date().isoformat()
    attempts = state.get('attempts', 0) if state.get('date_sast') == today else 0
    if attempts >= MAX_START_ATTEMPTS_PER_DAY:
        return {'state': 'DAILY_ATTEMPT_LIMIT'}
    last_start = _timestamp(state.get('last_start_at_utc'))
    if (last_start and
            (current_time - last_start).total_seconds() < RESTART_COOLDOWN_SECONDS):
        return {'state': 'RESTART_COOLDOWN'}

    marker = (dict(existing) if resume_existing_legacy_request else {
        'schema': 'viewpoint-maintenance-v1',
        'requested_at_utc': current_time.isoformat(),
        'collector_process_id': lifecycle['process_id'],
    })
    marker.update(
        phase='REQUESTED',
        state=('REQUESTED' if owner_state == 'RUNNING'
               else 'LEGACY_OWNER_RELEASED'),
    )
    if owner_state == 'FREE':
        marker['release_verified_at_utc'] = current_time.isoformat()
    try:
        with request_admission_lock(folder):
            existing = read_maintenance_marker(folder)
            same_legacy_request = bool(
                resume_existing_legacy_request and existing
                and existing.get('phase') == 'REQUESTED'
                and existing.get('state') in {'REQUESTED', 'RELEASE_TIMEOUT'}
                and existing.get('collector_process_id') == lifecycle.get('process_id')
            )
            if (existing and existing.get('phase') in {'REQUESTED', 'RESTARTING'}
                    and not same_legacy_request):
                return {'state': 'MAINTENANCE_ALREADY_ACTIVE',
                        'phase': existing.get('phase')}
            write_maintenance_marker(folder, marker)
    except TimeoutError:
        return {'state': 'REQUEST_ADMISSION_LOCK_TIMEOUT'}
    except (OSError, ValueError, TypeError) as exc:
        return {'state': 'MAINTENANCE_STATE_INVALID',
                'error_type': type(exc).__name__}
    deadline = monotonic() + drain_timeout_seconds
    old_started = _timestamp(lifecycle.get('started_at_utc'))
    browser_probe = browser_probe or _browser_process_state_for_profile
    launcher = launcher or _launch_setup
    legacy_owner_already_released = owner_state == 'FREE'
    if legacy_owner_already_released:
        event = run_once(
            root, now=datetime.now(timezone.utc), owner_probe=owner_probe,
            browser_probe=browser_probe, launcher=launcher,
        )
        if not event.get('launched_process_id'):
            if event.get('state') == 'OWNER_RUNNING':
                return {'state': 'MAINTENANCE_START_IN_PROGRESS',
                        'maintenance_phase': event.get('maintenance_phase')}
            marker.update(
                phase='START_FAILED',
                state=event.get('state', 'MAINTENANCE_RESTART_BLOCKED'),
                failed_at_utc=datetime.now(timezone.utc).isoformat(),
            )
            write_maintenance_marker(folder, marker)
            return {'state': event.get('state', 'MAINTENANCE_RESTART_BLOCKED'),
                    'maintenance_phase': event.get('maintenance_phase')}

    if not legacy_owner_already_released:
        while monotonic() <= deadline:
            owner_state = owner_probe(lock_path)
            lifecycle = _read_json(lifecycle_path)
            if (owner_state == 'FREE' and lifecycle
                    and lifecycle.get('state') == 'EXITED'
                    and lifecycle.get('exit_reason') == 'MAINTENANCE_REQUESTED'):
                event = run_once(
                    root, now=datetime.now(timezone.utc), owner_probe=owner_probe,
                    browser_probe=browser_probe, launcher=launcher,
                )
                if not event.get('launched_process_id'):
                    if event.get('state') == 'OWNER_RUNNING':
                        return {'state': 'MAINTENANCE_START_IN_PROGRESS',
                                'maintenance_phase': event.get('maintenance_phase')}
                    marker.update(
                        phase='START_FAILED',
                        state=event.get('state', 'MAINTENANCE_RESTART_BLOCKED'),
                        failed_at_utc=datetime.now(timezone.utc).isoformat(),
                    )
                    write_maintenance_marker(folder, marker)
                    return {'state': event.get('state', 'MAINTENANCE_RESTART_BLOCKED'),
                            'maintenance_phase': event.get('maintenance_phase')}
                break
            if owner_state not in {'RUNNING', 'FREE'}:
                marker.update(state='OWNER_STATE_UNAVAILABLE')
                write_maintenance_marker(folder, marker)
                return {'state': 'OWNER_STATE_UNAVAILABLE'}
            wait(min(0.5, max(0, deadline - monotonic())))
        else:
            marker.update(state='RELEASE_TIMEOUT')
            write_maintenance_marker(folder, marker)
            return {'state': 'MAINTENANCE_RELEASE_TIMEOUT'}

    startup_deadline = monotonic() + startup_timeout_seconds
    while monotonic() <= startup_deadline:
        lifecycle = _read_json(lifecycle_path)
        started = _timestamp(lifecycle.get('started_at_utc')) if lifecycle else None
        is_new_lifecycle = bool(started and (old_started is None or started > old_started))
        if is_new_lifecycle and lifecycle.get('state') == 'PANEL_VERIFIED':
            if (owner_probe(lock_path) == 'RUNNING'
                    and heartbeat_state(heartbeat_path, datetime.now(timezone.utc)) == 'FRESH'
                    and process_probe(lifecycle.get('process_id')) == 'COLLECTOR_PROCESS_VERIFIED'):
                return {'state': 'MAINTENANCE_RESTART_VERIFIED',
                        'process_id': lifecycle.get('process_id'),
                        'authentication': lifecycle.get('broker_authentication_state')}
        if is_new_lifecycle and lifecycle.get('state') == 'EXITED':
            return {'state': lifecycle.get('exit_reason', 'MAINTENANCE_RESTART_FAILED'),
                    'process_id': lifecycle.get('process_id'),
                    'authentication': lifecycle.get('broker_authentication_state')}
        wait(min(0.5, max(0, startup_deadline - monotonic())))
    return {'state': 'MAINTENANCE_STARTUP_PENDING'}


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--maintenance-restart', action='store_true')
    parser.add_argument('--drain-timeout-seconds', type=int, default=120)
    parser.add_argument('--startup-timeout-seconds', type=int, default=60)
    args = parser.parse_args()
    if args.maintenance_restart:
        result = request_maintenance_restart(
            drain_timeout_seconds=args.drain_timeout_seconds,
            startup_timeout_seconds=args.startup_timeout_seconds,
        )
    else:
        result = run_once()
    print(json.dumps(result, sort_keys=True))
    if args.maintenance_restart:
        return 0 if result.get('state') == 'MAINTENANCE_RESTART_VERIFIED' else 2
    return supervisor_exit_code(result)


if __name__ == '__main__':
    raise SystemExit(main())
