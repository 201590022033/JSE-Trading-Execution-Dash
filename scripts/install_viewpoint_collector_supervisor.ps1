[CmdletBinding(SupportsShouldProcess = $true)]
param()

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root '.venv\Scripts\pythonw.exe'
$taskName = 'JSE ViewPoint Collector Supervisor'
$arguments = '-m application.strategy_radar.viewpoint_supervisor'
$description = 'Starts or safely recovers the existing serialized ViewPoint collector. Does not authenticate or submit broker actions.'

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
    $existingTriggers = @($existing.Triggers)
    if ($existingTriggers.Count -ne 1) {
        throw "Refusing to replace an unexpected trigger layout on $taskName."
    }
    $existingBoundary = [datetime]::Parse($existingTriggers[0].StartBoundary)
    $triggerStart = $existingBoundary.Date.AddHours(7).AddMinutes(50)
    $userId = $existing.Principal.UserId
} else {
    $triggerStart = (Get-Date).Date.AddDays(1).AddHours(7).AddMinutes(50)
    $userId = [Security.Principal.WindowsIdentity]::GetCurrent().Name
}

$trigger = New-ScheduledTaskTrigger -Daily -At $triggerStart
$trigger.StartBoundary = $triggerStart.ToString('s')
$trigger.Repetition = New-CimInstance `
    -Namespace root/Microsoft/Windows/TaskScheduler `
    -ClassName MSFT_TaskRepetitionPattern `
    -ClientOnly `
    -Property @{
        Interval = 'PT5M'
        Duration = 'PT10H'
        StopAtDurationEnd = $false
    }

$taskAction = New-ScheduledTaskAction -Execute $python -Argument $arguments -WorkingDirectory $root
$principal = New-ScheduledTaskPrincipal `
    -UserId $userId `
    -LogonType Interactive -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet `
    -MultipleInstances IgnoreNew -StartWhenAvailable `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 2) `
    -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
$task = New-ScheduledTask -Action $taskAction -Trigger $trigger `
    -Principal $principal -Settings $settings `
    -Description $description

$needsUpdate = -not $existing
if ($existing) {
    $currentTrigger = $existingTriggers[0]
    $needsUpdate = (
        $currentTrigger.CimClass.CimClassName -ne 'MSFT_TaskDailyTrigger' -or
        $currentTrigger.StartBoundary -ne $trigger.StartBoundary -or
        $currentTrigger.Repetition.Interval -ne 'PT5M' -or
        $currentTrigger.Repetition.Duration -ne 'PT10H' -or
        $currentTrigger.Repetition.StopAtDurationEnd -ne $false -or
        $existing.Principal.UserId -ne $userId -or
        $existing.Principal.LogonType -ne 'Interactive' -or
        $existing.Principal.RunLevel -ne 'Limited' -or
        $existing.Settings.MultipleInstances -ne 'IgnoreNew' -or
        $existing.Settings.ExecutionTimeLimit -ne 'PT2M' -or
        -not $existing.Settings.StartWhenAvailable -or
        $existing.Settings.DisallowStartIfOnBatteries -ne $false -or
        $existing.Settings.StopIfGoingOnBatteries -ne $false
    )
}

if (-not $needsUpdate) {
    Write-Output "$taskName already has the required action, interactive principal and 07:50/5-minute/10-hour schedule."
    exit 0
}

if ($existing) {
    if ($PSCmdlet.ShouldProcess($taskName, 'Update the existing collector supervisor task')) {
        Set-ScheduledTask -TaskName $taskName -Action $taskAction -Trigger $trigger `
            -Principal $principal -Settings $settings | Out-Null
        Write-Output "Updated $taskName in place for 07:50 SAST, repeating every five minutes for ten hours."
    }
} elseif ($PSCmdlet.ShouldProcess($taskName, 'Register the collector supervisor task')) {
    Register-ScheduledTask -TaskName $taskName -InputObject $task | Out-Null
    Write-Output "Registered $taskName for 07:50 SAST, repeating every five minutes for ten hours."
}
