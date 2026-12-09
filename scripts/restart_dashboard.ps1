[CmdletBinding(SupportsShouldProcess = $true)]
param(
    [int]$Port = 5000,
    [int]$TimeoutSeconds = 30
)

$ErrorActionPreference = 'Stop'
$dashboardRoot = Split-Path -Parent $PSScriptRoot
$python = Join-Path $dashboardRoot '.venv\Scripts\python.exe'
$envLoader = Join-Path $PSScriptRoot 'load_local_env.ps1'
$taskName = 'Trading System Local PC Startup'
$tokenFile = Join-Path $dashboardRoot '.env.local'

if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    throw 'Project Python environment is missing.'
}
if (-not (Test-Path -LiteralPath $tokenFile -PathType Leaf)) {
    throw 'Private local dashboard configuration is missing.'
}

$token = & $python -c "import sys; from dotenv import dotenv_values; print(dotenv_values(sys.argv[1]).get('DASHBOARD_CONTROL_TOKEN', ''))" $tokenFile
if ($LASTEXITCODE -ne 0 -or -not $token -or $token.Trim().Length -lt 32) {
    throw 'Private dashboard control token is not configured.'
}
$headers = @{ 'X-Dashboard-Control-Token' = $token.Trim() }
$listeners = @(Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue)
if ($listeners.Count -gt 1) {
    throw 'Multiple dashboard listeners were found.'
}

$task = Get-ScheduledTask -TaskName $taskName -ErrorAction Stop
if ($task.State -eq 'Running') {
    throw 'Dashboard startup task is already running.'
}
foreach ($relatedTaskName in @('JSE ViewPoint Collector Supervisor', 'JSE Dash Morning Report')) {
    $relatedTask = Get-ScheduledTask -TaskName $relatedTaskName -ErrorAction SilentlyContinue
    if ($relatedTask -and $relatedTask.State -eq 'Running') {
        throw "Dashboard restart refused while '$relatedTaskName' is running."
    }
}

if ($listeners.Count -eq 1) {
    $health = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/health" -TimeoutSec 5
    $identity = $health.runtime_identity
    if ($health.mode -ne 'SHADOW' -or
        $health.live_execution -ne $false -or
        $identity.checkout -ne (Split-Path -Leaf $dashboardRoot) -or
        $identity.database.host -notin @('localhost', '127.0.0.1') -or
        $identity.database.backend -ne 'postgresql' -or
        $identity.database.port -ne 5433 -or
        $identity.database.database -ne 'trading') {
        throw 'Dashboard runtime identity does not match the operational checkout.'
    }

    . $envLoader
    $env:JSE_DASHBOARD_ROOT = $dashboardRoot
    $guard = @'
import json, os, sqlite3
from pathlib import Path
from urllib.parse import urlsplit
import psycopg

parts = urlsplit(os.environ.get('DATABASE_URL', ''))
if parts.hostname not in ('localhost', '127.0.0.1', '::1') or parts.port != 5433 or parts.path != '/trading':
    print(json.dumps({'state': 'WRONG_DATABASE'}))
    raise SystemExit(2)
try:
    connection = psycopg.connect(
        os.environ['DATABASE_URL'], connect_timeout=3,
        options='-c default_transaction_read_only=on -c statement_timeout=3000 -c lock_timeout=1000')
except psycopg.Error as error:
    print(json.dumps({'state': 'DATABASE_UNAVAILABLE', 'error_type': type(error).__name__}))
    raise SystemExit(5)
try:
    with connection.cursor() as cursor:
        cursor.execute('BEGIN READ ONLY')
        cursor.execute("SELECT current_database(), inet_server_port(), current_setting('transaction_read_only')")
        database, port, readonly = cursor.fetchone()
        cursor.execute(
            "SELECT count(*) FROM pg_stat_activity WHERE datname=current_database() "
            "AND usename=current_user AND pid<>pg_backend_pid() "
            "AND (state <> 'idle' OR xact_start IS NOT NULL)")
        active_database_work = cursor.fetchone()[0]
        connection.rollback()
finally:
    connection.close()

database_path = Path(os.environ['JSE_DASHBOARD_ROOT']) / 'runtime/local-swing-data/strategy-radar/watches.sqlite3'
if not database_path.is_file():
    print(json.dumps({'state': 'RADAR_STORE_MISSING'}))
    raise SystemExit(4)
uri = database_path.resolve().as_uri() + '?mode=ro'
sqlite_db = sqlite3.connect(uri, uri=True, timeout=2)
try:
    row = sqlite_db.execute(
        "SELECT count(*) FROM radar_daily_job WHERE state IN ('QUEUED', 'RUNNING')").fetchone()
    active_radar_jobs = row[0]
finally:
    sqlite_db.close()

print(json.dumps({
    'database': database, 'port': port, 'read_only': readonly,
    'active_database_work': active_database_work,
    'active_radar_jobs': active_radar_jobs}))
if database != 'trading' or port != 5433 or readonly.lower() != 'on' or active_database_work or active_radar_jobs:
    raise SystemExit(3)
'@ | & $python -
    if ($LASTEXITCODE -ne 0) {
        throw 'Dashboard restart refused because database or Radar work is active or misconfigured.'
    }

    $monitor = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/api/v1/strategy-radar/monitor" -TimeoutSec 5
    if ($null -eq $monitor.worker_running) {
        throw 'Dashboard monitor state could not be verified.'
    }
    if ($monitor.worker_running -eq $true) {
        throw 'Dashboard restart refused while the monitor worker is active.'
    }

    $requestState = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/api/system/control/status" -Headers $headers -TimeoutSec 5
    if ($requestState.state -ne 'RUNNING' -or $requestState.active_requests -ne 0) {
        throw 'Dashboard restart refused while HTTP requests are active.'
    }

    if (-not $PSCmdlet.ShouldProcess("Dashboard on port $Port", 'Gracefully stop and restart')) {
        return
    }

    $stopping = Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:$Port/api/system/control/shutdown" -Headers $headers -TimeoutSec 5
    if ($stopping.state -ne 'STOPPING') {
        throw 'Dashboard did not accept the graceful shutdown request.'
    }
    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    do {
        Start-Sleep -Milliseconds 500
        $remaining = @(Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue)
    } while ($remaining.Count -gt 0 -and (Get-Date) -lt $deadline)
    if ($remaining.Count -gt 0) {
        throw 'Dashboard did not release its listener before the timeout; no process was terminated.'
    }
}

if (-not $PSCmdlet.ShouldProcess("Scheduled task '$taskName'", 'Start dashboard')) {
    return
}
Start-ScheduledTask -TaskName $taskName
$deadline = (Get-Date).AddSeconds($TimeoutSeconds)
$healthy = $false
do {
    Start-Sleep -Milliseconds 500
    try {
        $health = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/health" -TimeoutSec 2
        $expectedRevision = (git -C $dashboardRoot rev-parse HEAD).Trim()
        $healthy = ($health.status -eq 'ok' -and $health.mode -eq 'SHADOW' -and
            $health.live_execution -eq $false -and
            $health.runtime_identity.revision -eq $expectedRevision -and
            $health.runtime_identity.database.port -eq 5433 -and
            $health.runtime_identity.database.database -eq 'trading')
    } catch {
        $healthy = $false
    }
} while (-not $healthy -and (Get-Date) -lt $deadline)
if (-not $healthy) {
    throw 'Dashboard did not become healthy with the expected operational identity.'
}

[pscustomobject]@{
    State = 'RESTARTED'
    Port = $Port
    Checkout = $health.runtime_identity.checkout
    Revision = $health.runtime_identity.revision
    Mode = $health.mode
    Database = "$($health.runtime_identity.database.host):$($health.runtime_identity.database.port)/$($health.runtime_identity.database.database)"
    LiveExecution = $health.live_execution
}
