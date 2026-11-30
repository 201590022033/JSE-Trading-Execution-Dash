param([switch]$Remove)
$ErrorActionPreference = 'Stop'
$reportTask = 'JSE Dash Morning Report'
$reportRoot = Split-Path -Parent $PSScriptRoot
$reportPython = Join-Path $reportRoot '.venv\Scripts\pythonw.exe'
$reportScript = Join-Path $PSScriptRoot 'send_morning_report.py'
if ($Remove) {
    $existing = Get-ScheduledTask -TaskName $reportTask -ErrorAction Stop
    $expectedArgument = '"' + $reportScript + '" --scheduled'
    if (@($existing.Actions).Count -ne 1 -or $existing.Actions[0].Execute -ne $reportPython -or $existing.Actions[0].Arguments -ne $expectedArgument) {
        throw 'Existing task does not match this installation; inspect it manually.'
    }
    Unregister-ScheduledTask -TaskName $reportTask -Confirm:$false -ErrorAction Stop
    Write-Output 'Morning report task removed.'
    return
}
if ((Get-TimeZone).Id -ne 'South Africa Standard Time') {
    throw 'Windows time zone must be South Africa Standard Time for the 08:00 task.'
}
$reportSettings = Join-Path $reportRoot 'runtime\daily-report\settings.json'
if (-not (Test-Path -LiteralPath $reportPython) -or -not (Test-Path -LiteralPath $reportSettings)) {
    throw 'The project Python and configured mail settings are required.'
}
if (Get-ScheduledTask -TaskName $reportTask -ErrorAction SilentlyContinue) {
    throw 'A morning report task already exists. Inspect it before changing it.'
}
$reportAction = New-ScheduledTaskAction -Execute $reportPython -Argument ('"' + $reportScript + '" --scheduled') -WorkingDirectory $reportRoot
$reportTrigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday,Tuesday,Wednesday,Thursday,Friday -At '08:00'
$reportUser = [Security.Principal.WindowsIdentity]::GetCurrent().Name
$reportPrincipal = New-ScheduledTaskPrincipal -UserId $reportUser -LogonType Interactive -RunLevel Limited
$reportOptions = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 45)
Register-ScheduledTask -TaskName $reportTask -Action $reportAction -Trigger $reportTrigger -Principal $reportPrincipal -Settings $reportOptions | Out-Null
Write-Output 'Morning report task registered for weekdays at 08:00 SAST. JSE holidays are checked by the report.'
