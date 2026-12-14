"""Safe attachment to the owner's already-open Edge profile for ViewPoint."""
import json
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from importlib.metadata import PackageNotFoundError, version as package_version
import os
from pathlib import Path
import re
import shutil
import subprocess
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, build_opener
from zoneinfo import ZoneInfo


CONFIG_NAME = 'viewpoint-edge-cdp.json'
# Minimum for late/manual starts and the fixed wait in older lifecycle records.
EDGE_ATTACH_SECONDS = 30 * 60
CONFIG_SCHEMA = 'viewpoint-edge-cdp-v1'
DOWNLOAD_CANARY_NAME = 'viewpoint-edge-download-canary.json'
DOWNLOAD_CANARY_SCHEMA = 'viewpoint-edge-download-canary-v1'
DOWNLOAD_CANARY_PAYLOAD = b'JSE_VIEWPOINT_DOWNLOAD_CANARY_V1\n'
DOWNLOAD_CANARY_PAYLOAD_SHA256 = sha256(DOWNLOAD_CANARY_PAYLOAD).hexdigest()


def edge_wait_seconds(start):
    """Cover the remaining 07:50 SAST + PT10H supervisor window on one socket."""
    if start.tzinfo is None or start.utcoffset() is None:
        raise ValueError('Edge connection clock must be timezone-aware')
    local = start.astimezone(ZoneInfo('Africa/Johannesburg'))
    opening = local.replace(hour=7, minute=50, second=0, microsecond=0)
    closing = opening + timedelta(hours=10)
    if opening <= local < closing:
        return max(EDGE_ATTACH_SECONDS, (closing - local).total_seconds())
    return EDGE_ATTACH_SECONDS


class BrowserConnectionError(RuntimeError):
    """A connection could not be proven to target the configured Edge profile."""

    def __init__(self, state):
        self.state = state
        super().__init__(state)


def load_edge_connection_config(folder):
    """Load a CDP contract or discover Edge's active debugging endpoint.

    Edge writes ``DevToolsActivePort`` in the current user-data root after
    remote debugging is enabled in ``edge://inspect``. Detecting that file
    allows the existing collector to reuse an already-open profile without
    starting its separate sign-in browser.
    """
    path = Path(folder) / CONFIG_NAME
    if not path.exists():
        local_app_data = os.environ.get('LOCALAPPDATA')
        if not local_app_data:
            return None
        root = Path(local_app_data) / 'Microsoft' / 'Edge' / 'User Data'
        active_port = root / 'DevToolsActivePort'
        if not active_port.is_file():
            return None
        try:
            lines = active_port.read_text(encoding='ascii').splitlines()
            port = int(lines[0]) if lines else None
            websocket_path = lines[1] if len(lines) > 1 else None
        except (OSError, UnicodeError, ValueError, TypeError) as exc:
            raise BrowserConnectionError('CDP_CONFIG_INVALID') from exc
        if (port is None or not 1024 <= port <= 65535
                or not isinstance(websocket_path, str)
                or not re.fullmatch(r'/devtools/browser/[A-Za-z0-9_-]+', websocket_path)):
            raise BrowserConnectionError('CDP_CONFIG_INVALID')
        return {
            'endpoint_url': f'http://127.0.0.1:{port}',
            'port': port,
            'user_data_dir': str(root.resolve()),
            'websocket_path': websocket_path,
            'source': 'edge-active-port',
        }
    try:
        value = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError, TypeError) as exc:
        raise BrowserConnectionError('CDP_CONFIG_INVALID') from exc
    if (not isinstance(value, dict)
            or value.get('schema') != CONFIG_SCHEMA
            or set(value) != {'schema', 'endpoint_url', 'user_data_dir'}):
        raise BrowserConnectionError('CDP_CONFIG_INVALID')
    endpoint = value.get('endpoint_url')
    try:
        parsed = urlsplit(endpoint) if isinstance(endpoint, str) else None
    except ValueError as exc:
        raise BrowserConnectionError('CDP_CONFIG_INVALID') from exc
    try:
        port = parsed.port if parsed is not None else None
    except ValueError:
        port = None
    if (parsed is None or parsed.scheme != 'http'
            or parsed.hostname != '127.0.0.1'
            or port is None or not 1024 <= port <= 65535
            or parsed.path not in ('', '/') or parsed.query or parsed.fragment
            or parsed.username or parsed.password):
        raise BrowserConnectionError('CDP_CONFIG_INVALID')
    root = value.get('user_data_dir')
    if (not isinstance(root, str) or not root.strip()
            or not Path(root).is_absolute()):
        raise BrowserConnectionError('CDP_CONFIG_INVALID')
    return {
        'endpoint_url': f'http://127.0.0.1:{parsed.port}',
        'port': port,
        'user_data_dir': str(Path(root).resolve()),
        'source': 'explicit-config',
    }


def active_profile_directories(config):
    """Return the open profile directories recorded by this Edge user-data root."""
    root = Path(config['user_data_dir'])
    if not root.is_dir():
        return None
    try:
        state = json.loads((root / 'Local State').read_text(encoding='utf-8'))
    except (OSError, ValueError, TypeError):
        return None
    profile = state.get('profile') if isinstance(state, dict) else None
    info_cache = profile.get('info_cache') if isinstance(profile, dict) else None
    active_profiles = (profile.get('last_active_profiles')
                       if isinstance(profile, dict) else None)
    if (not isinstance(info_cache, dict) or not isinstance(active_profiles, list)
            or not active_profiles
            or not all(isinstance(item, str) and item in info_cache
                       and (root / item).is_dir() for item in active_profiles)):
        return None
    return active_profiles


def profile_identity_state(config):
    """Require active Edge profile metadata in the configured user-data root."""
    return ('CDP_PROFILE_READY' if active_profile_directories(config)
            else 'CDP_PROFILE_NOT_FOUND')


def edge_profile_binding(config):
    """Return nonreversible bindings for the Edge root and active profile set."""
    profiles = active_profile_directories(config)
    websocket_path = config.get('websocket_path')
    if (not profiles or not isinstance(websocket_path, str)
            or not re.fullmatch(r'/devtools/browser/[A-Za-z0-9_-]+', websocket_path)):
        return None
    root = str(Path(config['user_data_dir']).resolve()).casefold()
    active = json.dumps(sorted(profiles), separators=(',', ':')).encode('utf-8')
    return {
        'user_data_root_sha256': sha256(root.encode('utf-8')).hexdigest(),
        'active_profiles_sha256': sha256(active).hexdigest(),
        'websocket_path_sha256': sha256(websocket_path.encode('ascii')).hexdigest(),
    }


def edge_download_canary(folder, *, browser_version=None, config=None):
    """Return a passed local-download canary record, or None when unverified."""
    if config is None:
        return None
    path = Path(folder) / DOWNLOAD_CANARY_NAME
    try:
        value = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError, TypeError):
        return None
    try:
        current_playwright = package_version('playwright')
    except PackageNotFoundError:
        return None
    try:
        timestamp = value.get('tested_at_utc')
        tested_at = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
    except (AttributeError, ValueError, TypeError):
        return None
    if tested_at.tzinfo is None or tested_at.utcoffset() is None:
        return None
    if (tested_at.astimezone(timezone.utc)
            > datetime.now(timezone.utc) + timedelta(minutes=1)):
        return None
    binding = edge_profile_binding(config)
    if (not isinstance(value, dict)
            or value.get('schema') != DOWNLOAD_CANARY_SCHEMA
            or value.get('status') != 'PASSED'
            or not isinstance(value.get('browser_version'), str)
            or not value.get('browser_version').startswith('Edg/')
            or browser_version is not None
            and value.get('browser_version') != browser_version
            or not isinstance(value.get('playwright_version'), str)
            or value.get('playwright_version') != current_playwright
            or value.get('download_event_verified') is not True
            or value.get('download_path_verified') is not True
            or value.get('payload_sha256') != DOWNLOAD_CANARY_PAYLOAD_SHA256
            or not isinstance(value.get('user_data_root_sha256'), str)
            or not re.fullmatch(r'[0-9a-f]{64}', value['user_data_root_sha256'])
            or not isinstance(value.get('active_profiles_sha256'), str)
            or not re.fullmatch(r'[0-9a-f]{64}', value['active_profiles_sha256'])
            or binding is None or any(
                value.get(key) != expected for key, expected in binding.items())):
        return None
    return value


def edge_download_canary_state(folder, *, browser_version=None, config=None):
    """Keep attached collection disabled until its download event/path is proven."""
    if config is None:
        return 'CDP_DOWNLOAD_CANARY_REQUIRED'
    return ('CDP_DOWNLOAD_CANARY_READY' if edge_download_canary(
        folder, browser_version=browser_version, config=config)
            else 'CDP_DOWNLOAD_CANARY_REQUIRED')


def edge_process_state(config, *, run=subprocess.run, powershell=None):
    """Prove the configured loopback port belongs to Edge and the expected data root."""
    if os.name != 'nt':
        return 'CDP_PROCESS_PROBE_UNAVAILABLE'
    powershell = powershell or shutil.which('powershell.exe')
    if not powershell:
        return 'CDP_PROCESS_PROBE_UNAVAILABLE'
    script = r'''
$ErrorActionPreference = 'Stop'
$expectedRoot = [System.IO.Path]::GetFullPath($env:JSE_VIEWPOINT_EDGE_USER_DATA_DIR).TrimEnd([char]'\')
$port = $env:JSE_VIEWPOINT_EDGE_CDP_PORT
$profilePattern = '--user-data-dir(?:=|\s+)(?:"([^"]+)"|(\S+))'
$connections = @(Get-NetTCPConnection -LocalPort ([int]$port) -State Listen -ErrorAction SilentlyContinue)
if ($connections.Count -eq 0) { 'CDP_ENDPOINT_UNAVAILABLE'; exit }
if (@($connections | Where-Object { $_.LocalAddress -ne '127.0.0.1' }).Count -gt 0) {
    'CDP_PROCESS_MISMATCH'; exit
}
$owners = @($connections | Select-Object -ExpandProperty OwningProcess -Unique)
if ($owners.Count -ne 1) { 'CDP_PROCESS_AMBIGUOUS'; exit }
$process = Get-CimInstance Win32_Process -Filter ("ProcessId={0}" -f [int]$owners[0])
if ((-not $process) -or ($process.Name -ne 'msedge.exe') -or
        (-not $process.CommandLine) -or (-not $process.ExecutablePath)) {
    'CDP_PROCESS_PROBE_UNAVAILABLE'; exit
}
$owner = Invoke-CimMethod -InputObject $process -MethodName GetOwner
$currentOwner = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
if ($owner.ReturnValue -ne 0 -or "$($owner.Domain)\$($owner.User)" -ine $currentOwner) {
    'CDP_PROCESS_MISMATCH'; exit
}
$signature = Get-AuthenticodeSignature -FilePath $process.ExecutablePath
if ($signature.Status -ne 'Valid' -or
        $signature.SignerCertificate.Subject -notmatch 'Microsoft Corporation') {
    'CDP_PROCESS_MISMATCH'; exit
}
$rootMatch = [regex]::Match($process.CommandLine, $profilePattern,
        [System.Text.RegularExpressions.RegexOptions]::IgnoreCase)
$browserRoot = if ($rootMatch.Success) {
    if ($rootMatch.Groups[1].Success) { $rootMatch.Groups[1].Value }
    else { $rootMatch.Groups[2].Value }
} else { Join-Path $env:LOCALAPPDATA 'Microsoft\Edge\User Data' }
try {
    $resolvedRoot = [System.IO.Path]::GetFullPath($browserRoot).TrimEnd([char]'\')
} catch { 'CDP_PROCESS_PROBE_UNAVAILABLE'; exit }
if (-not [string]::Equals($resolvedRoot, $expectedRoot,
        [System.StringComparison]::OrdinalIgnoreCase)) {
    'CDP_PROFILE_MISMATCH'; exit
}
$browserRoots = @(Get-CimInstance Win32_Process -Filter "Name='msedge.exe'" |
    Where-Object { $_.CommandLine -and $_.CommandLine -notmatch '(?:^|\s)--type=' })
if ($browserRoots.Count -ne 1 -or $browserRoots[0].ProcessId -ne $process.ProcessId) {
    'CDP_PROCESS_AMBIGUOUS'; exit
}
'CDP_PROCESS_READY'
'''
    environment = os.environ.copy()
    environment['JSE_VIEWPOINT_EDGE_USER_DATA_DIR'] = config['user_data_dir']
    environment['JSE_VIEWPOINT_EDGE_CDP_PORT'] = str(config['port'])
    try:
        result = run(
            [powershell, '-NoProfile', '-Command', script],
            stdin=subprocess.DEVNULL, capture_output=True, text=True,
            encoding='utf-8', errors='replace', timeout=5, check=False,
            env=environment,
        )
    except (OSError, subprocess.SubprocessError):
        return 'CDP_PROCESS_PROBE_UNAVAILABLE'
    state = (result.stdout or '').strip()
    if result.returncode != 0 or state not in {
            'CDP_PROCESS_READY', 'CDP_PROCESS_MISMATCH',
            'CDP_PROCESS_AMBIGUOUS', 'CDP_PROCESS_PROBE_UNAVAILABLE',
            'CDP_PROFILE_MISMATCH', 'CDP_ENDPOINT_UNAVAILABLE'}:
        return 'CDP_PROCESS_PROBE_UNAVAILABLE'
    return state


class _NoRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, *_args, **_kwargs):
        return None


def _open_edge_endpoint(url, *, timeout):
    return build_opener(_NoRedirectHandler(), ProxyHandler({})).open(
        url, timeout=timeout)


def edge_endpoint_info(config, *, open_url=_open_edge_endpoint,
                       process_probe=edge_process_state):
    """Return a pinned loopback websocket after process and profile checks."""
    profile_state = profile_identity_state(config)
    if profile_state != 'CDP_PROFILE_READY':
        return profile_state, None
    process_state = process_probe(config)
    if process_state != 'CDP_PROCESS_READY':
        return process_state, None
    if config.get('source') == 'edge-active-port':
        websocket_path = config.get('websocket_path')
        if (not isinstance(websocket_path, str)
                or not re.fullmatch(
                    r'/devtools/browser/[A-Za-z0-9_-]+', websocket_path)):
            return 'CDP_ENDPOINT_MISMATCH', None
        # Edge's approval-based edge://inspect mode exposes a WebSocket path
        # but intentionally returns 404 from /json/version. The process and
        # data-root checks above bind this path to the signed Edge instance;
        # Playwright's Browser.version is checked after the CDP handshake.
        config.pop('browser_version', None)
        return ('CDP_READY',
                f"ws://127.0.0.1:{config['port']}{websocket_path}")
    try:
        with open_url(config['endpoint_url'] + '/json/version', timeout=1) as response:
            if getattr(response, 'status', 200) != 200:
                return 'CDP_ENDPOINT_UNAVAILABLE', None
            details = json.loads(response.read().decode('utf-8'))
    except (OSError, URLError, TimeoutError, ValueError, TypeError):
        return 'CDP_ENDPOINT_UNAVAILABLE', None
    browser_name = str(details.get('Browser', '')).lower() if isinstance(details, dict) else ''
    if (not isinstance(details, dict)
            or not ('microsoft edge' in browser_name or 'edg/' in browser_name)):
        return 'CDP_BROWSER_MISMATCH', None
    config['browser_version'] = str(details.get('Browser', ''))
    try:
        websocket = urlsplit(str(details.get('webSocketDebuggerUrl', '')))
    except ValueError:
        return 'CDP_ENDPOINT_MISMATCH', None
    try:
        websocket_port = websocket.port
        websocket_loopback = websocket.hostname in ('localhost', '127.0.0.1')
    except (ValueError, TypeError):
        websocket_port = None
        websocket_loopback = False
    expected_path = config.get('websocket_path')
    if (websocket.scheme != 'ws' or not websocket_loopback
            or websocket_port != config['port']
            or not websocket.path.startswith('/devtools/browser/')
            or websocket.username or websocket.password or websocket.query
            or websocket.fragment
            or expected_path is not None and websocket.path != expected_path):
        return 'CDP_ENDPOINT_MISMATCH', None
    config['websocket_path'] = websocket.path
    return 'CDP_READY', f'ws://127.0.0.1:{websocket_port}{websocket.path}'


def edge_endpoint_state(config, *, open_url=_open_edge_endpoint,
                        process_probe=edge_process_state):
    """Classify the configured Edge endpoint without connecting or navigating."""
    return edge_endpoint_info(
        config, open_url=open_url, process_probe=process_probe)[0]
