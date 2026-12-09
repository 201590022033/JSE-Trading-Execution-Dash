param(
    [int]$Port = 5000,
    [string]$ReportDirectory = '',
    [switch]$Background,
    [switch]$JoinLocalMacroEvents
)
$ErrorActionPreference = 'Stop'
$dashboardRoot = Split-Path -Parent $PSScriptRoot
$dashboardPython = Join-Path $dashboardRoot '.venv/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $dashboardPython)) { throw 'Project Python environment is missing.' }
Push-Location $dashboardRoot
try { . (Join-Path $PSScriptRoot 'load_local_env.ps1') }
finally { Pop-Location }
$controlTokenProvider = Join-Path $PSScriptRoot 'get_dashboard_control_token.ps1'
$env:DASHBOARD_CONTROL_TOKEN = & $controlTokenProvider
if (-not $env:DASHBOARD_CONTROL_TOKEN -or $env:DASHBOARD_CONTROL_TOKEN.Length -lt 32) {
    throw 'Private dashboard control token is unavailable.'
}
try { $databaseUri = [Uri]$env:DATABASE_URL }
catch { throw 'Operational dashboard database identity is invalid.' }
if ($env:APP_MODE -ne 'SHADOW' -or
    $databaseUri.Scheme -notin @('postgres', 'postgresql') -or
    $databaseUri.Host -notin @('localhost', '127.0.0.1', '::1') -or
    $databaseUri.Port -ne 5433 -or $databaseUri.AbsolutePath -ne '/trading') {
    throw 'Operational dashboard requires the configured localhost:5433/trading SHADOW identity.'
}
if (-not $ReportDirectory) { $ReportDirectory = Join-Path $dashboardRoot 'runtime/local-backtest' }
$env:LOCAL_BACKTEST_REPORT_DIR = [IO.Path]::GetFullPath($ReportDirectory)
$env:HOST = '127.0.0.1'
$env:PORT = [string]$Port
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:OST_LOCAL_IMPORT_ENABLED = '1'
if ($JoinLocalMacroEvents) {
    $env:EVENT_PREPARATION_DATABASE_URL = $env:DATABASE_URL
}
$existingListeners = @(Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue)
if ($existingListeners.Count -gt 0) {
    throw "Refusing to start a second dashboard because port $Port is already in use."
}
if ($Background) {
    $dashboardLogs = Join-Path $dashboardRoot 'runtime'
    New-Item -ItemType Directory -Path $dashboardLogs -Force | Out-Null
    $dashboardProcess = Start-Process -FilePath $dashboardPython -ArgumentList 'app.py' `
        -WorkingDirectory $dashboardRoot -WindowStyle Hidden -PassThru `
        -RedirectStandardOutput (Join-Path $dashboardLogs 'dashboard.stdout.log') `
        -RedirectStandardError (Join-Path $dashboardLogs 'dashboard.stderr.log')
    [pscustomobject]@{ State = 'STARTED_IN_BACKGROUND'; ProcessId = $dashboardProcess.Id; URL = "http://127.0.0.1:$Port/" }
    exit 0
}
Push-Location $dashboardRoot
try { & $dashboardPython app.py }
finally { Pop-Location }
