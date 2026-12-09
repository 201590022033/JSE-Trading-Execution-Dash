$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root '.venv\Scripts\pythonw.exe'
$taskName = 'JSE ViewPoint Collector Supervisor'
$arguments = '-m application.strategy_radar.viewpoint_supervisor'

if (-not (Test-Path -LiteralPath $python)) {
    throw 'Operational virtual-environment pythonw.exe is missing.'
}

$existing = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
if ($existing) {
    $action = $existing.Actions | Select-Object -First 1
    if ($action.Execute -ne $python -or $action.Arguments -ne $arguments -or
        $action.WorkingDirectory -ne $root) {
        throw "Refusing to replace an unrelated task named $taskName."
    }
    Write-Output 'Collector supervisor task is already registered.'
    exit 0
}

$trigger = New-ScheduledTaskTrigger -Daily -At (Get-Date -Hour 7 -Minute 50 -Second 0)
$trigger.StartBoundary = (Get-Date).Date.AddDays(1).AddHours(7).AddMinutes(50).ToString('s')
$trigger.Repetition.Interval = 'PT5M'
$trigger.Repetition.Duration = 'PT10H'
$trigger.Repetition.StopAtDurationEnd = $false

$taskAction = New-ScheduledTaskAction -Execute $python -Argument $arguments -WorkingDirectory $root
$principal = New-ScheduledTaskPrincipal `
    -UserId ([Security.Principal.WindowsIdentity]::GetCurrent().Name) `
    -LogonType Interactive -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet `
    -MultipleInstances IgnoreNew -StartWhenAvailable `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 2) `
    -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
$task = New-ScheduledTask -Action $taskAction -Trigger $trigger `
    -Principal $principal -Settings $settings `
    -Description 'Starts or safely recovers the existing serialized ViewPoint collector. Does not authenticate or submit broker actions.'

Register-ScheduledTask -TaskName $taskName -InputObject $task | Out-Null
Write-Output "Registered $taskName for 07:50 SAST, repeating every five minutes through the collection session."
