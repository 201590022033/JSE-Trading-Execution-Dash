$ErrorActionPreference = 'Stop'
$project = Split-Path -Parent $PSScriptRoot
$python = Join-Path $project '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) {
    throw 'The existing project virtual-environment Python was not found.'
}
Push-Location $project
try {
    & $python -m application.strategy_radar.viewpoint_supervisor `
        --maintenance-restart --drain-timeout-seconds 120 --startup-timeout-seconds 60
    exit $LASTEXITCODE
} finally {
    Pop-Location
}
