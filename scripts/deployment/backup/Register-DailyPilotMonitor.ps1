[CmdletBinding()]
param([ValidateSet('Prepare','Arm','Status','Disable')][string]$Action='Status')
$ErrorActionPreference='Stop'
$name='ATStudio - Daily Backup Monitor 20261205'
$owner='ATStudio finite backup monitor / ats-pilot-20261205'
$task=Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
if ($task -and $task.Description -ne $owner) { throw 'Existing task has another owner.' }
if ($Action -eq 'Disable') {
    if ($task) { Disable-ScheduledTask -TaskName $name | Out-Null }
    return
}
if ($Action -in 'Prepare','Arm') {
    $python=(& python -E -s -c 'import sys; print(sys.executable)').Trim()
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $python -PathType Leaf)) { throw 'Python unavailable.' }
    $entry=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot 'daily_windows.py')).Path
    if ($Action -eq 'Arm') {
        & $python -E -s -B $entry probe
        if ($LASTEXITCODE -ne 0) { throw 'Authenticated VPS probe required before arming.' }
    }
    $runner=Join-Path (Split-Path -Parent $python) 'pythonw.exe'
    if (-not (Test-Path -LiteralPath $runner -PathType Leaf)) { throw 'Background Python unavailable.' }
    $argument='-E -s -B "' + $entry + '" poll'
    $sid=[Security.Principal.WindowsIdentity]::GetCurrent().User.Value
    if ($task) {
        $taskSid=$task.Principal.UserId
        if ($taskSid -notmatch '^S-1-') {
            $taskSid=([Security.Principal.NTAccount]::new($taskSid)).Translate([Security.Principal.SecurityIdentifier]).Value
        }
        if (@($task.Actions).Count -ne 1 -or $task.Actions[0].Execute -ne $runner -or
            $task.Actions[0].Arguments -ne $argument -or $taskSid -ne $sid -or
            $task.Principal.RunLevel -ne 'Limited' -or $task.Principal.LogonType -ne 'Interactive' -or
            $task.Settings.MultipleInstances -ne 'IgnoreNew' -or -not $task.Settings.StartWhenAvailable -or
            @($task.Triggers | Where-Object {$_.Repetition.Interval -eq 'PT5M'}).Count -ne 1) {
            throw 'Existing task definition does not match.'
        }
        if ($Action -eq 'Arm') { Enable-ScheduledTask -TaskName $name | Out-Null }
    } else {
        $startup=New-ScheduledTaskTrigger -AtLogOn -User $sid
        $poll=New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 5)
        $principal=New-ScheduledTaskPrincipal -UserId $sid -LogonType Interactive -RunLevel Limited
        $setting=New-ScheduledTaskSettingsSet -StartWhenAvailable -DontStopIfGoingOnBatteries -AllowStartIfOnBatteries -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 12) -Disable:($Action -eq 'Prepare')
        $step=New-ScheduledTaskAction -Execute $runner -Argument $argument
        Register-ScheduledTask -TaskName $name -Description $owner -Trigger $startup,$poll -Principal $principal -Settings $setting -Action $step | Out-Null
    }
    if ($Action -eq 'Arm') { Start-ScheduledTask -TaskName $name }
}
$result=Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
if ($result) {
    $info=Get-ScheduledTaskInfo -TaskName $name
    [PSCustomObject]@{State=[string]$result.State; Logon=[string]$result.Principal.LogonType;
        RunLevel=[string]$result.Principal.RunLevel; LastResult=$info.LastTaskResult; NextRun=$info.NextRunTime}
} else { 'NOT_ARMED' }
