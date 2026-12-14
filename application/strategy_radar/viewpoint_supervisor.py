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
from .viewpoint_browser_connection import (
    BrowserConnectionError,
    DOWNLOAD_CANARY_NAME,
    EDGE_ATTACH_SECONDS,
    edge_endpoint_state,
    load_edge_connection_config,
)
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
MAX_FAILED_RECOVERIES_PER_DAY = 1
MAX_MAINTENANCE_RESTARTS_PER_DAY = 1
SAST = ZoneInfo('Africa/Johannesburg')
ATTACHED_LOSS = 'ATTACHED_BROKER_CONTEXT_LOST'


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
                     maintenance_phase=None, maintenance_release_confirmed=False,
                     maintenance_launch_started_at_utc=None,
                     failed_recovery_requested=False):
    """Return a safe one-shot action; authentication is never inferred from a process."""
    if owner_state == 'RUNNING':
        return 'OWNER_RUNNING'
    if owner_state != 'FREE':
        return 'OWNER_LOCK_UNAVAILABLE'
    if browser_state in (None, 'UNAVAILABLE'):
        return 'BROWSER_STATE_UNAVAILABLE'
    if browser_state.startswith('CDP_') and browser_state not in {
            'CDP_READY', 'CDP_DOWNLOAD_CANARY_REQUIRED'}:
        return 'CDP_BROWSER_UNAVAILABLE'
    if browser_state == 'DEDICATED_PROFILE_IN_USE':
        return 'DEDICATED_PROFILE_IN_USE'
    if browser_state == 'BROKER_SESSION_UNCERTAIN':
        return 'BROKER_SESSION_UNCERTAIN'
    if lifecycle and lifecycle.get('exit_reason') == ATTACHED_LOSS:
        if browser_state != 'CDP_READY':
            return 'CDP_BROWSER_UNAVAILABLE'
        # A lost tab must not trigger another approval prompt on every check.
        # Both older clean-exit receipts and newer error receipts are eligible
        # for the same audited recovery, followed by normal next-day startup.
        if (not failed_recovery_requested
                and _same_sast_day(lifecycle.get('recorded_at_utc'), now)):
            return ATTACHED_LOSS

    if maintenance_phase == 'RESTARTING':
        launch_started = _timestamp(maintenance_launch_started_at_utc)
        if launch_started is None:
            return 'MAINTENANCE_RESTART_STATE_UNAVAILABLE'
        lifecycle_started = _timestamp((lifecycle or {}).get('started_at_utc'))
        if lifecycle_started is None or lifecycle_started <= launch_started:
            return 'MAINTENANCE_START_PENDING'
        if lifecycle.get('state') == 'STARTING':
            return 'START_PENDING'
        if lifecycle.get('state') == 'EXITED':
            return 'MAINTENANCE_RESTART_FAILED'
        return 'MAINTENANCE_START_PENDING'

    maintenance_released = bool(
        maintenance_phase == 'REQUESTED' and lifecycle
        and lifecycle.get('state') == 'EXITED'
        and maintenance_release_confirmed
    )
    if maintenance_phase == 'REQUESTED' and not maintenance_released:
        return 'MAINTENANCE_RELEASE_UNCONFIRMED'

    # A verified owner-authorised maintenance release is a separate, bounded
    # start class. It must not be blocked by the automatic failure retry cap.
    if maintenance_released:
        return 'START_REQUIRED'

    # An audited one-shot recovery is the only path allowed to retry a recorded
    # authentication-form startup failure after the owner restores the session.
    # _supervise validates the marker, profile, ownership, pending requests and
    # recovery limits again before any launch occurs.
    if failed_recovery_requested:
        return 'FAILED_RECOVERY_START_REQUIRED'

    # Authentication failures do not become recoverable merely because the
    # SAST date changed. Keep tomorrow's scheduler from opening another login
    # context until an attached, verified Edge session or an audited one-shot
    # recovery is available.
    if (lifecycle and lifecycle.get('state') == 'EXITED'
            and (lifecycle.get('broker_authentication_state') == 'AUTHENTICATION_REQUIRED'
                 or lifecycle.get('exit_reason') == 'AUTHENTICATION_PENDING_WINDOW_ENDED')):
        return 'AUTHENTICATION_REQUIRED'

    if (lifecycle and lifecycle.get('state') == 'EXITED'
            and _same_sast_day(lifecycle.get('started_at_utc'), now)):
        if (lifecycle.get('broker_authentication_state') == 'AUTHENTICATION_REQUIRED'
                or lifecycle.get('exit_reason') == 'AUTHENTICATION_PENDING_WINDOW_ENDED'):
            return 'AUTHENTICATION_REQUIRED'
        if lifecycle.get('exit_reason') in {
                'VIEWPOINT_PANEL_NOT_VERIFIED', 'MAINTENANCE_AUTHENTICATION_REQUIRED'}:
            return 'VIEWPOINT_PANEL_NOT_VERIFIED'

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
    try:
        connection = load_edge_connection_config(Path(profile).parent)
    except BrowserConnectionError as exc:
        return exc.state
    if connection is not None:
        # Only chart exports need a download check. The existing OST reader
        # uses visible menu and table controls on the attached page.
        return edge_endpoint_state(connection)
    # A prior attachment is sticky, including when Edge is closed or its
    # debugging endpoint disappears. Never open a parallel sign-in then.
    if _requires_attachment(Path(profile).parent):
        return 'CDP_ENDPOINT_UNAVAILABLE'
    if os.name != 'nt':
        return 'UNAVAILABLE'
    powershell = shutil.which('powershell.exe')
    if not powershell:
        raise OSError('POWERSHELL_UNAVAILABLE')
    script = r'''
$ErrorActionPreference = 'Stop'
$profile = [System.IO.Path]::GetFullPath($env:JSE_VIEWPOINT_EDGE_PROFILE_PATH).TrimEnd([char]'\')
$titles = @{}
Get-Process -Name msedge -ErrorAction SilentlyContinue | ForEach-Object {
    if ($_.MainWindowTitle) { $titles[[string]$_.Id] = $_.MainWindowTitle }
}
$profileInUse = $false
$brokerSession = $false
$tabProbeComplete = $false
$processCount = 0
$profilePattern = '--user-data-dir(?:=|\s+)(?:"([^"]+)"|(\S+))'
Get-CimInstance Win32_Process -Filter "Name='msedge.exe'" | ForEach-Object {
    $processCount = $processCount + 1
    $commandLine = $_.CommandLine
    if ($commandLine) {
        foreach ($match in [regex]::Matches(
                $commandLine, $profilePattern,
                [System.Text.RegularExpressions.RegexOptions]::IgnoreCase)) {
            $processProfile = $match.Groups[1].Value
            if (-not $processProfile) { $processProfile = $match.Groups[2].Value }
            try {
                $resolvedProfile = [System.IO.Path]::GetFullPath($processProfile).TrimEnd([char]'\')
                if ([string]::Equals($resolvedProfile, $profile,
                        [System.StringComparison]::OrdinalIgnoreCase)) {
                    $profileInUse = $true
                }
            } catch { }
        }
        if ($commandLine -match 'viewpoint\.iress\.co\.za|securities\.standardbank\.co\.za') {
            $brokerSession = $true
        }
    }
    $title = $titles[[string]$_.ProcessId]
    if ($title -and $title -match 'viewpoint|online trading|standard bank ost') {
        $brokerSession = $true
    }
}
if ($profileInUse) { 'DEDICATED_PROFILE_IN_USE' }
elseif ($brokerSession) { 'BROKER_SESSION_UNCERTAIN' }
else {
    try {
        Add-Type -AssemblyName UIAutomationClient -ErrorAction Stop
        Add-Type -AssemblyName UIAutomationTypes -ErrorAction Stop
        $tabCondition = New-Object System.Windows.Automation.PropertyCondition(
            [System.Windows.Automation.AutomationElement]::ControlTypeProperty,
            [System.Windows.Automation.ControlType]::TabItem)
        $tabProbeComplete = $true
        Get-Process -Name msedge -ErrorAction SilentlyContinue | ForEach-Object {
            if ($_.MainWindowHandle -eq 0) { return }
            $window = [System.Windows.Automation.AutomationElement]::FromHandle($_.MainWindowHandle)
            $tabs = $window.FindAll(
                [System.Windows.Automation.TreeScope]::Descendants, $tabCondition)
            for ($index = 0; $index -lt $tabs.Count; $index++) {
                $tabName = $tabs.Item($index).Current.Name
                if ($tabName -match 'viewpoint|standard online share trading|online trading|standard bank ost') {
                    $script:brokerSession = $true
                }
            }
        }
    } catch {
        $tabProbeComplete = $false
    }
    if ($brokerSession) { 'BROKER_SESSION_UNCERTAIN' }
    elseif (-not $tabProbeComplete -and $processCount -gt 0) { 'BROKER_SESSION_UNCERTAIN' }
    elseif ($processCount -gt 0) { 'UNRELATED_EDGE_PRESENT' }
    else { 'NONE' }
}
'''
    environment = os.environ.copy()
    environment['JSE_VIEWPOINT_EDGE_PROFILE_PATH'] = os.path.abspath(os.fspath(profile))
    result = subprocess.run(
        [powershell, '-NoProfile', '-Command', script],
        stdin=subprocess.DEVNULL, capture_output=True, text=True,
        encoding='utf-8', errors='replace', timeout=10, check=False,
        env=environment,
    )
    if result.returncode:
        raise RuntimeError('EDGE_PROCESS_PROBE_FAILED')
    output = result.stdout.strip()
    if output not in {
            'DEDICATED_PROFILE_IN_USE', 'BROKER_SESSION_UNCERTAIN',
            'UNRELATED_EDGE_PRESENT', 'NONE'}:
        raise ValueError('Edge process probe returned an invalid state')
    return output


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


def _pending_request_count(folder):
    from .viewpoint_export_coord import manual_portfolio_expired, read_portfolio_command

    queue = Path(folder) / 'viewpoint-requests'
    if not queue.is_dir():
        return 0
    now = datetime.now(timezone.utc)
    return sum(
        1 for path in queue.glob('*.json')
        if re.fullmatch(r'[0-9a-f]{32}', path.stem)
        and not path.with_suffix('.result').exists()
        and not manual_portfolio_expired(read_portfolio_command(path) or {}, now)
    )


def _startup_failure_class(folder, lifecycle):
    if lifecycle.get('state') not in {'EXITED', 'AUTHENTICATION_REQUIRED'}:
        return None
    try:
        diagnostic = _read_json(folder / 'viewpoint-startup-diagnostic.json') or {}
    except (OSError, TypeError, ValueError):
        return None
    started = _timestamp(lifecycle.get('started_at_utc'))
    recorded = _timestamp(diagnostic.get('recorded_at_utc'))
    if (type(lifecycle.get('process_id')) is not int
            or diagnostic.get('process_id') != lifecycle['process_id']
            or started is None or recorded is None or recorded < started):
        return None
    failure = diagnostic.get('failure_class')
    return failure if isinstance(failure, str) and failure in {
        'AUTHENTICATION_FORM_VISIBLE', 'WORKSHEET_NOT_DISCOVERED', 'CDP_ATTACH_TIMEOUT',
        'VIEWPOINT_NAVIGATION_NOT_COMMITTED', 'VIEWPOINT_NAVIGATION_INTERRUPTED',
        'OST_NAVIGATION_NOT_COMMITTED', 'OST_LAUNCHER_NOT_VERIFIED',
        'AMBIGUOUS_VIEWPOINT_TABS',
        # Earlier releases use the combined class for a pre-commit timeout.
        'NAVIGATION_OR_CHART_TIMEOUT', 'BROWSER_RESTORE_ERROR',
    } else None


def failed_collector_recovery_status(root=ROOT, *, now=None):
    """Return a local, value-free status for the dashboard maintenance panel."""
    root = Path(root).resolve()
    now = now or datetime.now(timezone.utc)
    folder = root / 'runtime' / 'local-swing-data' / 'strategy-radar'
    try:
        state = _read_json(folder / 'viewpoint-supervisor-state.json') or {}
        lifecycle = _read_json(folder / 'viewpoint-collector-lifecycle.json') or {}
        marker = read_maintenance_marker(folder)
        today = now.astimezone(SAST).date().isoformat()
        attempts = state.get('attempts', 0) if state.get('date_sast') == today else 0
        recoveries = (state.get('failed_recovery_attempts', 0)
                      if state.get('date_sast') == today else 0)
        maintenance_restarts = (
            state.get('maintenance_restarts_today', 0)
            if state.get('date_sast') == today else 0)
        attach_deadline = None
        attach_owner = None
        if (lifecycle.get('state') == 'STARTING'
                and lifecycle.get('stage') == 'attach to the configured Edge profile'):
            recorded = _timestamp(lifecycle.get('recorded_at_utc'))
            deadline = _timestamp(lifecycle.get('edge_attach_deadline_utc'))
            if deadline is not None:
                attach_deadline = deadline.isoformat()
            elif recorded:
                # A collector launched by the previous revision only waits 30 minutes.
                attach_deadline = (recorded + timedelta(seconds=EDGE_ATTACH_SECONDS)).isoformat()
            lock_path = folder / 'viewpoint-collector.lock'
            attach_owner = (_collector_owner_state(lock_path) if lock_path.exists() else 'FREE')
        return {
            'state': lifecycle.get('state', 'UNKNOWN'),
            'edge_attach_deadline_utc': attach_deadline,
            'edge_attach_owner': attach_owner,
            'exit_reason': lifecycle.get('exit_reason'),
            'error_type': lifecycle.get('error_type'),
            'startup_failure_class': _startup_failure_class(folder, lifecycle),
            'broker_authentication_state': lifecycle.get(
                'broker_authentication_state', 'UNVERIFIED'),
            'heartbeat': heartbeat_state(
                folder / 'viewpoint-requests' / 'heartbeat', now),
            'last_supervisor_state': state.get('last_state', 'UNKNOWN'),
            'automatic_attempts_today': attempts,
            'failed_recovery_attempts_today': recoveries,
            'maintenance_restarts_today': maintenance_restarts,
            'pending_requests': _pending_request_count(folder),
            'maintenance_phase': marker.get('phase') if marker else None,
            'recovery_request_state': marker.get('state') if marker and str(
                marker.get('phase', '')).startswith('FAILED_RECOVERY_') else None,
            'live_execution': False,
        }
    except (OSError, TypeError, ValueError):
        return {'state': 'STATUS_UNAVAILABLE', 'live_execution': False}


def _recoverable_failure(folder, lifecycle):
    """Validate the failure identically at operator request and at launch."""
    if (not lifecycle or lifecycle.get('state') != 'EXITED'
            or type(lifecycle.get('process_id')) is not int
            or lifecycle['process_id'] <= 0):
        return False
    reason = lifecycle.get('exit_reason')
    error = lifecycle.get('error_type')
    if reason == ATTACHED_LOSS:
        # Earlier attached collectors recorded a lost broker tab as exit 0.
        # Only these exact receipts permit recovery with a null error type.
        code = lifecycle.get('exit_code')
        return (type(code) is int and 'error_type' in lifecycle
                and ((code == 0 and error is None) or (code == 1 and error == ATTACHED_LOSS))
                and lifecycle.get('broker_authentication_state') == 'BROWSER_CONTEXT_UNAVAILABLE'
                and lifecycle.get('stage') in {
                    'serve existing OST portfolio requests',
                    'serve existing ViewPoint chart requests'})
    if not isinstance(error, str) or not error:
        return False
    return (reason == 'COLLECTOR_ERROR'
            or (reason == 'VIEWPOINT_PANEL_NOT_VERIFIED'
                and lifecycle.get('broker_authentication_state') == 'AUTHENTICATION_REQUIRED'
                and _startup_failure_class(folder, lifecycle) == 'AUTHENTICATION_FORM_VISIBLE'))


def _recovery_browser_available(folder, lifecycle, browser_state):
    if lifecycle.get('exit_reason') == ATTACHED_LOSS:
        return browser_state == 'CDP_READY' and _requires_attachment(folder)
    return browser_state in {
        'NONE', 'UNRELATED_EDGE_PRESENT', 'CDP_READY', 'CDP_DOWNLOAD_CANARY_REQUIRED'}


def request_failed_collector_recovery(root=ROOT, *, now=None, owner_probe=None,
                                      browser_probe=None):
    """Queue one bounded recovery for a failed owner; the supervisor does the launch."""
    root = Path(root).resolve()
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError('Recovery clock must be timezone-aware')
    now = now.astimezone(timezone.utc)
    folder = root / 'runtime' / 'local-swing-data' / 'strategy-radar'
    folder.mkdir(parents=True, exist_ok=True)
    queue = folder / 'viewpoint-requests'
    queue.mkdir(parents=True, exist_ok=True)
    owner_probe = owner_probe or _collector_owner_state
    browser_probe = browser_probe or _browser_process_state_for_profile
    try:
        with process_lock(folder / 'viewpoint-supervisor.lock'):
            with request_admission_lock(folder):
                state = _read_json(folder / 'viewpoint-supervisor-state.json') or {}
                lifecycle = _read_json(folder / 'viewpoint-collector-lifecycle.json')
                marker = read_maintenance_marker(folder)
                if (not isinstance(state, dict)
                        or type(state.get('attempts', 0)) is not int
                        or state.get('attempts', 0) < 0):
                    return {'state': 'SUPERVISOR_STATE_INVALID'}
                if not lifecycle:
                    return {'state': 'FAILED_COLLECTOR_NOT_FOUND'}
                if not _recoverable_failure(folder, lifecycle):
                    return {'state': 'FAILED_COLLECTOR_NOT_RECOVERABLE'}
                owner_state = owner_probe(folder / 'viewpoint-collector.lock')
                if owner_state != 'FREE':
                    return {'state': ('COLLECTOR_OWNER_RUNNING' if owner_state == 'RUNNING'
                                      else 'COLLECTOR_OWNER_UNAVAILABLE')}
                heartbeat = heartbeat_state(
                    queue / 'heartbeat', now)
                if heartbeat not in {'MISSING', 'STALE'}:
                    return {'state': 'COLLECTOR_HEARTBEAT_PRESENT',
                            'heartbeat': heartbeat}
                if (marker and marker.get('phase') in {
                        'REQUESTED', 'RESTARTING', 'FAILED_RECOVERY_REQUESTED',
                        'FAILED_RECOVERY_STARTED'}):
                    if not _stale_failed_recovery_superseded(
                            marker, lifecycle, now, owner_state=owner_state,
                            heartbeat=heartbeat):
                        return {'state': 'RECOVERY_ALREADY_ACTIVE'}
                    retired = dict(marker)
                    retired.update(
                        phase='FAILED_RECOVERY_FAILED',
                        state='STALE_PRIOR_RECOVERY_SUPERSEDED',
                        resolved_at_utc=now.isoformat(),
                        resolution_reason='LATER_EXITED_COLLECTOR_CONFIRMED',
                        superseded_by_process_id=lifecycle.get('process_id'),
                    )
                    write_maintenance_marker(folder, retired)
                    _write_event(folder, {
                        'schema': 'viewpoint-supervisor-event-v1',
                        'checked_at_utc': now.isoformat(),
                        'state': 'STALE_FAILED_RECOVERY_RETIRED',
                        'previous_request_id': marker.get('request_id'),
                        'previous_launch_process_id': marker.get('launch_process_id'),
                        'superseded_by_process_id': lifecycle.get('process_id'),
                        'broker_authentication_state': lifecycle.get(
                            'broker_authentication_state', 'UNVERIFIED'),
                    })
                profile = folder / 'viewpoint-edge-profile'
                if not profile.is_dir():
                    return {'state': 'COLLECTOR_PROFILE_MISSING'}
                try:
                    browser_state = browser_probe(profile)
                except (OSError, RuntimeError, ValueError,
                        subprocess.SubprocessError) as exc:
                    return {'state': 'COLLECTOR_BROWSER_UNAVAILABLE',
                            'browser_state': 'UNAVAILABLE',
                            'error_type': type(exc).__name__}
                if not _recovery_browser_available(folder, lifecycle, browser_state):
                    return {'state': 'COLLECTOR_BROWSER_UNAVAILABLE',
                            'browser_state': browser_state}
                pending = _pending_request_count(folder)
                if pending:
                    return {'state': 'PENDING_VIEWPOINT_REQUESTS',
                            'pending_requests': pending}
                today = now.astimezone(SAST).date().isoformat()
                attempts = (state.get('failed_recovery_attempts', 0)
                            if state.get('date_sast') == today else 0)
                if type(attempts) is not int or attempts < 0:
                    return {'state': 'SUPERVISOR_STATE_INVALID'}
                if attempts >= MAX_FAILED_RECOVERIES_PER_DAY:
                    return {'state': 'DAILY_FAILED_RECOVERY_LIMIT'}
                last_start = _timestamp(state.get('last_start_at_utc'))
                if (last_start and
                        (now - last_start).total_seconds() < RESTART_COOLDOWN_SECONDS):
                    return {'state': 'RESTART_COOLDOWN'}
                marker = {
                    'schema': 'viewpoint-maintenance-v1',
                    'phase': 'FAILED_RECOVERY_REQUESTED',
                    'state': 'REQUESTED',
                    'requested_at_utc': now.isoformat(),
                    'failed_process_id': lifecycle.get('process_id'),
                    'failed_error_type': lifecycle.get('error_type'),
                    'failed_exit_reason': lifecycle.get('exit_reason'),
                    'failed_started_at_utc': lifecycle.get('started_at_utc'),
                    'request_id': os.urandom(16).hex(),
                }
                write_maintenance_marker(folder, marker)
                return {'state': 'FAILED_RECOVERY_REQUESTED',
                        'request_id': marker['request_id']}
    except TimeoutError:
        return {'state': 'RECOVERY_ADMISSION_LOCK_TIMEOUT'}
    except (OSError, ValueError, TypeError) as exc:
        return {'state': 'RECOVERY_STATE_UNAVAILABLE',
                'error_type': type(exc).__name__}


def _failed_recovery_request_valid(marker, lifecycle, state, now, folder):
    if (not marker or marker.get('phase') != 'FAILED_RECOVERY_REQUESTED'
            or marker.get('state') != 'REQUESTED'
            or not _recoverable_failure(folder, lifecycle)
            or marker.get('failed_process_id') != lifecycle.get('process_id')
            or marker.get('failed_exit_reason') != lifecycle.get('exit_reason')
            or 'failed_error_type' not in marker
            or marker.get('failed_error_type') != lifecycle.get('error_type')):
        return False
    if (lifecycle.get('exit_reason') == ATTACHED_LOSS
            and marker.get('failed_started_at_utc') != lifecycle.get('started_at_utc')):
        return False
    if not _same_sast_day(marker.get('requested_at_utc'), now):
        return False
    today = now.astimezone(SAST).date().isoformat()
    recoveries = state.get('failed_recovery_attempts', 0) if state.get('date_sast') == today else 0
    return type(recoveries) is int and 0 <= recoveries < MAX_FAILED_RECOVERIES_PER_DAY


def _stale_failed_recovery_superseded(marker, lifecycle, now, *, owner_state,
                                     heartbeat):
    """Recognize a prior failed launch only after a later collector exited."""
    launched = _timestamp((marker or {}).get('launched_at_utc'))
    lifecycle_started = _timestamp((lifecycle or {}).get('started_at_utc'))
    lifecycle_recorded = _timestamp((lifecycle or {}).get('recorded_at_utc'))
    return bool(
        marker and marker.get('phase') == 'FAILED_RECOVERY_STARTED'
        and marker.get('state') == 'LAUNCHED'
        and lifecycle and lifecycle.get('state') == 'EXITED'
        and type(marker.get('launch_process_id')) is int
        and marker.get('launch_process_id') > 0
        and type(lifecycle.get('process_id')) is int
        and lifecycle.get('process_id') > 0
        and marker.get('launch_process_id') != lifecycle.get('process_id')
        and launched is not None and lifecycle_started is not None
        and lifecycle_recorded is not None
        and lifecycle_started > launched
        and lifecycle_recorded >= lifecycle_started
        and owner_state == 'FREE'
        and heartbeat in {'MISSING', 'STALE'}
        and now.astimezone(timezone.utc) >= lifecycle_recorded
    )


def _planned_maintenance_release_confirmed(marker, lifecycle, state):
    """Accept only this request's collector-written release and clean lifecycle."""
    if (not marker or marker.get('phase') != 'REQUESTED'
            or marker.get('state') not in {'RELEASED', 'RELEASE_TIMEOUT'}
            or not lifecycle or lifecycle.get('state') != 'EXITED'
            or lifecycle.get('exit_code') != 0
            # A recoverable worksheet-restore timeout can remain in this field
            # after setup later verifies the panel and enters the serve stage.
            # The clean exit, verified authentication, serve stage and matching
            # request/process checks below still gate this narrow case.
            or lifecycle.get('error_type') not in (None, 'TimeoutError')
            or lifecycle.get('exit_reason') not in {
                'MAINTENANCE_REQUESTED', 'COLLECTOR_STOPPED_CLEANLY'}
            or lifecycle.get('broker_authentication_state') not in {
                'VIEWPOINT_PANEL_VERIFIED_AT_STARTUP', 'OST_SESSION_VERIFIED_AT_STARTUP'}
            or not str(lifecycle.get('stage', '')).startswith('serve')):
        return False
    process_id = lifecycle.get('process_id')
    request_id = marker.get('request_id')
    return bool(
        type(process_id) is int and process_id > 0
        and marker.get('collector_process_id') == process_id
        and isinstance(request_id, str)
        and re.fullmatch(r'[0-9a-f]{32}', request_id)
        and state.get('maintenance_request_id') == request_id
    )


def _requires_attachment(folder):
    return ((folder / 'viewpoint-edge-attach-only.json').exists()
            or (folder / DOWNLOAD_CANARY_NAME).exists())


def _launch_setup(root, log_path):
    powershell = shutil.which('powershell.exe')
    if not powershell:
        raise OSError('POWERSHELL_UNAVAILABLE')
    setup_script = root / 'scripts' / 'setup_viewpoint_collector.ps1'
    if not setup_script.is_file():
        raise FileNotFoundError('VIEWPOINT_SETUP_SCRIPT_MISSING')
    log_path.parent.mkdir(parents=True, exist_ok=True)
    environment = os.environ.copy()
    if _requires_attachment(log_path.parent):
        environment['JSE_VIEWPOINT_ATTACH_EXISTING_ONLY'] = '1'
    log_handle = log_path.open('ab')
    try:
        flags = _setup_creation_flags()
        process = subprocess.Popen(
            [powershell, '-NoProfile', '-ExecutionPolicy', 'Bypass',
             '-File', str(setup_script)],
            cwd=str(root), stdin=subprocess.DEVNULL,
            stdout=log_handle, stderr=subprocess.STDOUT,
            creationflags=flags, env=environment,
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
        'CDP_BROWSER_UNAVAILABLE',
        ATTACHED_LOSS,
        'DEDICATED_PROFILE_IN_USE',
        'BROKER_SESSION_UNCERTAIN',
        'AUTHENTICATION_REQUIRED',
        'VIEWPOINT_PANEL_NOT_VERIFIED',
        'MAINTENANCE_RELEASE_UNCONFIRMED',
        'DAILY_ATTEMPT_LIMIT',
        'DAILY_MAINTENANCE_RESTART_LIMIT',
        'MAINTENANCE_RESTART_STATE_UNAVAILABLE',
        'MAINTENANCE_RESTART_FAILED',
        'MAINTENANCE_RESTART_BLOCKED_PENDING_REQUESTS',
        'FAILED_RECOVERY_BLOCKED_PENDING_REQUESTS',
        'FAILED_RECOVERY_REQUEST_INVALID',
        'FAILED_RECOVERY_STATE_UNAVAILABLE',
        'COLLECTOR_OWNER_UNAVAILABLE',
        'COLLECTOR_BROWSER_UNAVAILABLE',
        'COLLECTOR_HEARTBEAT_PRESENT',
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
    maintenance_restarts = state.get('maintenance_restarts_today', 0)
    if type(maintenance_restarts) is not int or maintenance_restarts < 0:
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
    pending_requests = _pending_request_count(folder)
    browser_state = None
    browser_error = None
    if owner_state == 'FREE':
        try:
            browser_state = browser_probe(
                root / 'runtime' / 'local-swing-data' / 'strategy-radar'
                / 'viewpoint-edge-profile')
        except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
            browser_error = type(exc).__name__

    if browser_state in {'CDP_READY', 'CDP_DOWNLOAD_CANARY_REQUIRED'}:
        preference = folder / 'viewpoint-edge-attach-only.json'
        if not preference.exists():
            atomic_json(preference, {'schema': 'viewpoint-edge-attach-only-v1'})

    if (maintenance and maintenance.get('phase') == 'FAILED_RECOVERY_STARTED'
            and maintenance.get('state') == 'LAUNCHED'
            and owner_state == 'RUNNING' and heartbeat == 'FRESH'
            and lifecycle and lifecycle.get('state') in {'PANEL_VERIFIED', 'OST_SESSION_VERIFIED'}):
        launched = _timestamp(maintenance.get('launched_at_utc'))
        started = _timestamp(lifecycle.get('started_at_utc'))
        if launched and started and launched < started <= now:
            maintenance.update(
                phase='FAILED_RECOVERY_VERIFIED', state=lifecycle['state'],
                collector_process_id=lifecycle.get('process_id'),
                resolved_at_utc=now.astimezone(timezone.utc).isoformat())
            write_maintenance_marker(folder, maintenance)

    failed_recovery_requested = bool(
        owner_state == 'FREE' and heartbeat in {'MISSING', 'STALE'}
        and pending_requests == 0
        and _failed_recovery_request_valid(maintenance, lifecycle, state, now, folder)
    )
    legacy_release_confirmed = bool(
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
    )
    planned_release_confirmed = _planned_maintenance_release_confirmed(
        maintenance, lifecycle, state)
    maintenance_released = bool(
        maintenance and maintenance.get('phase') == 'REQUESTED'
        and (planned_release_confirmed or legacy_release_confirmed)
    )
    action = startup_decision(
        owner_state=owner_state, browser_state=browser_state, heartbeat=heartbeat,
        state=state, lifecycle=lifecycle, now=now,
        maintenance_phase=maintenance.get('phase') if maintenance else None,
        failed_recovery_requested=failed_recovery_requested,
        maintenance_release_confirmed=(planned_release_confirmed
                                       or legacy_release_confirmed),
        maintenance_launch_started_at_utc=(
            maintenance.get('launched_at_utc') if maintenance
            and maintenance.get('phase') == 'RESTARTING' else None
        ),
    )
    if (_failed_recovery_request_valid(maintenance, lifecycle, state, now, folder)
            and pending_requests > 0):
        action = 'FAILED_RECOVERY_BLOCKED_PENDING_REQUESTS'
    if maintenance_released and pending_requests > 0:
        action = 'MAINTENANCE_RESTART_BLOCKED_PENDING_REQUESTS'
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
        'pending_requests': pending_requests,
    }

    today = now.astimezone(SAST).date().isoformat()
    if state.get('date_sast') != today:
        state = {'schema': 'viewpoint-supervisor-state-v1',
                 'date_sast': today, 'attempts': 0,
                 'failed_recovery_attempts': 0,
                 'maintenance_restarts_today': 0}
    state.setdefault('maintenance_restarts_today', 0)
    state['last_checked_at_utc'] = event['checked_at_utc']
    state['last_state'] = action

    if action == 'FAILED_RECOVERY_START_REQUIRED':
        try:
            with request_admission_lock(folder):
                maintenance = read_maintenance_marker(folder)
                owner_state = owner_probe(folder / 'viewpoint-collector.lock')
                heartbeat = heartbeat_state(heartbeat_path, now)
                browser_state = browser_probe(
                    folder / 'viewpoint-edge-profile') if owner_state == 'FREE' else None
                lifecycle = _read_json(lifecycle_path)
                if not _failed_recovery_request_valid(
                        maintenance, lifecycle, state, now, folder):
                    event['state'] = 'FAILED_RECOVERY_REQUEST_INVALID'
                elif owner_state != 'FREE':
                    event['state'] = ('COLLECTOR_OWNER_RUNNING' if owner_state == 'RUNNING'
                                      else 'COLLECTOR_OWNER_UNAVAILABLE')
                elif heartbeat not in {'MISSING', 'STALE'}:
                    event['state'] = 'COLLECTOR_HEARTBEAT_PRESENT'
                elif not _recovery_browser_available(folder, lifecycle, browser_state):
                    event['state'] = 'COLLECTOR_BROWSER_UNAVAILABLE'
                    event['edge_state'] = browser_state or 'UNAVAILABLE'
                elif _pending_request_count(folder):
                    event['state'] = 'FAILED_RECOVERY_BLOCKED_PENDING_REQUESTS'
                    event['pending_requests'] = _pending_request_count(folder)
                else:
                    state['failed_recovery_attempts'] = (
                        state.get('failed_recovery_attempts', 0) + 1)
                    state['last_start_at_utc'] = event['checked_at_utc']
                    state['last_start_process_id'] = None
                    maintenance.update(
                        phase='FAILED_RECOVERY_STARTED', state='STARTING',
                        started_at_utc=event['checked_at_utc'])
                    write_maintenance_marker(folder, maintenance)
                    atomic_json(state_path, state)
                    try:
                        process_id = launcher(root, folder / 'viewpoint-collector-startup.log')
                    except (OSError, subprocess.SubprocessError) as exc:
                        maintenance.update(
                            phase='FAILED_RECOVERY_FAILED', state='SUPERVISOR_LAUNCH_FAILED',
                            failed_at_utc=event['checked_at_utc'],
                            error_type=type(exc).__name__)
                        write_maintenance_marker(folder, maintenance)
                        state['last_state'] = 'START_FAILED'
                        event['state'] = 'START_FAILED'
                        event['error_type'] = type(exc).__name__
                    else:
                        state['last_start_process_id'] = process_id
                        maintenance.update(
                            state='LAUNCHED', launch_process_id=process_id,
                            launched_at_utc=event['checked_at_utc'])
                        write_maintenance_marker(folder, maintenance)
                        event['state'] = 'FAILED_RECOVERY_LAUNCHED'
                        event['operator_recovery'] = True
                        event['launched_process_id'] = process_id
                    state['last_state'] = event['state']
                atomic_json(state_path, state)
                _write_event(folder, event)
                return event
        except (OSError, RuntimeError, ValueError, TypeError,
                subprocess.SubprocessError, TimeoutError) as exc:
            event['state'] = 'FAILED_RECOVERY_STATE_UNAVAILABLE'
            event['error_type'] = type(exc).__name__
            _write_event(folder, event)
            return event

    if (action == 'START_REQUIRED'
            and _stale_failed_recovery_superseded(
                maintenance, lifecycle, now, owner_state=owner_state,
                heartbeat=heartbeat)):
        retired = dict(maintenance)
        retired.update(
            phase='FAILED_RECOVERY_FAILED',
            state='STALE_PRIOR_RECOVERY_SUPERSEDED',
            resolved_at_utc=now.astimezone(timezone.utc).isoformat(),
            resolution_reason='SCHEDULED_RETRY_AFTER_CONFIRMED_EXIT',
            superseded_by_process_id=lifecycle.get('process_id'),
        )
        write_maintenance_marker(folder, retired)
        _write_event(folder, {
            'schema': 'viewpoint-supervisor-event-v1',
            'checked_at_utc': now.astimezone(timezone.utc).isoformat(),
            'state': 'STALE_FAILED_RECOVERY_RETIRED',
            'previous_request_id': maintenance.get('request_id'),
            'previous_launch_process_id': maintenance.get('launch_process_id'),
            'superseded_by_process_id': lifecycle.get('process_id'),
            'broker_authentication_state': lifecycle.get(
                'broker_authentication_state', 'UNVERIFIED'),
        })
        maintenance = retired
        event['maintenance_phase'] = retired['phase']

    if action == 'START_REQUIRED':
        maintenance_restart = maintenance_released
        if maintenance_restart:
            if (maintenance.get('request_id')
                    != state.get('maintenance_request_id')
                    or state.get('maintenance_restarts_today', 0) < 1):
                event['state'] = 'MAINTENANCE_RESTART_STATE_UNAVAILABLE'
                state['last_state'] = event['state']
                atomic_json(state_path, state)
                _write_event(folder, event)
                return event
            maintenance.update(
                phase='RESTARTING',
                state='RESTARTING',
                restart_started_at_utc=event['checked_at_utc'],
            )
            write_maintenance_marker(folder, maintenance)
        else:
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
        if maintenance_restart:
            maintenance.update(
                state='STARTING',
                launch_process_id=process_id,
                launched_at_utc=event['checked_at_utc'],
            )
            write_maintenance_marker(folder, maintenance)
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
        if (lifecycle.get('state') not in {'PANEL_VERIFIED', 'OST_SESSION_VERIFIED'}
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
            or state.get('attempts', 0) < 0
            or type(state.get('maintenance_restarts_today', 0)) is not int
            or state.get('maintenance_restarts_today', 0) < 0):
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
    maintenance_restarts = (
        state.get('maintenance_restarts_today', 0)
        if state.get('date_sast') == today else 0)
    if (maintenance_restarts >= MAX_MAINTENANCE_RESTARTS_PER_DAY
            and not resume_existing_legacy_request):
        return {'state': 'DAILY_MAINTENANCE_RESTART_LIMIT'}
    last_start = _timestamp(state.get('last_start_at_utc'))
    if (last_start and
            (current_time - last_start).total_seconds() < RESTART_COOLDOWN_SECONDS):
        return {'state': 'RESTART_COOLDOWN'}

    request_id = (existing or {}).get('request_id') if resume_existing_legacy_request else None
    request_id = request_id or os.urandom(16).hex()
    marker = (dict(existing) if resume_existing_legacy_request else {
        'schema': 'viewpoint-maintenance-v1',
        'requested_at_utc': current_time.isoformat(),
        'collector_process_id': lifecycle['process_id'],
    })
    marker.update(
        phase='REQUESTED',
        state=('REQUESTED' if owner_state == 'RUNNING'
               else 'LEGACY_OWNER_RELEASED'),
        request_id=request_id,
    )
    if owner_state == 'FREE':
        marker['release_verified_at_utc'] = current_time.isoformat()
    try:
        with process_lock(folder / 'viewpoint-supervisor.lock'):
            with request_admission_lock(folder):
                current = _read_json(state_path) or {
                    'schema': 'viewpoint-supervisor-state-v1',
                    'date_sast': today, 'attempts': 0,
                    'failed_recovery_attempts': 0,
                    'maintenance_restarts_today': 0,
                }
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
                if (current.get('schema') not in (None, 'viewpoint-supervisor-state-v1')
                        or type(current.get('attempts', 0)) is not int
                        or current.get('attempts', 0) < 0
                        or type(current.get('maintenance_restarts_today', 0)) is not int
                        or current.get('maintenance_restarts_today', 0) < 0):
                    return {'state': 'MAINTENANCE_STATE_INVALID', 'error_type': 'ValueError'}
                today_count = (current.get('maintenance_restarts_today', 0)
                               if current.get('date_sast') == today else 0)
                request_already_counted = bool(
                    same_legacy_request
                    and current.get('date_sast') == today
                    and current.get('maintenance_request_id') == request_id
                )
                if not request_already_counted:
                    if today_count >= MAX_MAINTENANCE_RESTARTS_PER_DAY:
                        return {'state': 'DAILY_MAINTENANCE_RESTART_LIMIT'}
                    if current.get('date_sast') != today:
                        current = {
                            'schema': 'viewpoint-supervisor-state-v1',
                            'date_sast': today,
                            'attempts': 0,
                            'failed_recovery_attempts': 0,
                            'maintenance_restarts_today': 0,
                        }
                    current['maintenance_restarts_today'] = today_count + 1
                    current['maintenance_request_id'] = request_id
                if current.get('schema') is None:
                    current['schema'] = 'viewpoint-supervisor-state-v1'
                if current.get('date_sast') != today:
                    current['date_sast'] = today
                last_start = _timestamp(current.get('last_start_at_utc'))
                if (last_start and (current_time - last_start).total_seconds()
                        < RESTART_COOLDOWN_SECONDS):
                    return {'state': 'RESTART_COOLDOWN'}
                current['last_state'] = 'MAINTENANCE_REQUESTED'
                atomic_json(state_path, current)
                if (existing and str(existing.get('phase', '')).startswith('FAILED_RECOVERY_')
                        and not same_legacy_request):
                    _write_event(folder, {
                        'schema': 'viewpoint-supervisor-event-v1',
                        'checked_at_utc': current_time.isoformat(),
                        'state': 'PRIOR_MAINTENANCE_MARKER_SUPERSEDED',
                        'maintenance_phase': existing.get('phase'),
                        'maintenance_state': existing.get('state'),
                        'request_id': existing.get('request_id'),
                        'broker_authentication_state': (
                            lifecycle.get('broker_authentication_state', 'UNVERIFIED')),
                    })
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
            if event.get('state') not in {
                    'OWNER_RUNNING', 'MAINTENANCE_START_PENDING', 'START_PENDING'}:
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
            released_marker = read_maintenance_marker(folder)
            current_state = _read_json(state_path) or {}
            if (owner_state == 'FREE' and _planned_maintenance_release_confirmed(
                    released_marker, lifecycle, current_state)):
                event = run_once(
                    root, now=datetime.now(timezone.utc), owner_probe=owner_probe,
                    browser_probe=browser_probe, launcher=launcher,
                )
                if not event.get('launched_process_id'):
                    if event.get('state') in {
                            'OWNER_RUNNING', 'MAINTENANCE_START_PENDING', 'START_PENDING'}:
                        break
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
        if is_new_lifecycle and lifecycle.get('state') in {'PANEL_VERIFIED', 'OST_SESSION_VERIFIED'}:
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
