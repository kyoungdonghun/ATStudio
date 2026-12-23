[CmdletBinding()]
param([ValidateSet('Preview','Arm','Status','Disable')][string]$Action='Status')
$ErrorActionPreference='Stop'
$name='ATStudio - B2 Evening 20261223'
$owner='ATStudio B2 monitor WI-20261223-ATS-020 / ats-b2e-20261213'
$start='2026-12-23T22:51:00'
$stop='2026-12-23T23:50:00'
$slots=@('22:53','22:58','23:36','23:45') | ForEach-Object { "2026-12-23T${_}:00" }
if ((Get-TimeZone).Id -ne 'Korea Standard Time') { throw 'KST clock required' }
$sid=[Security.Principal.WindowsIdentity]::GetCurrent().User.Value
$python=(& python -I -S -B -c 'import sys; print(sys.executable)').Trim()
if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $python -PathType Leaf)) {throw 'Python unavailable'}
$runner=Join-Path (Split-Path -Parent $python) 'pythonw.exe'
if (-not (Test-Path -LiteralPath $runner -PathType Leaf)) {throw 'Background Python unavailable'}
$entry=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot 'continue_pc.py')).Path
$pin='e1a7e6346b6d5597975b3223b1b642b4b8ddb4a50d701b229143e7167c47f588'
$code="import sys,hashlib,pathlib;p=sys.argv[1];b=pathlib.Path(p).read_bytes();sys.argv=[p,'tick'];sys.exit(76) if hashlib.sha256(b).hexdigest()!='$pin' else exec(compile(b,p,'exec'),dict(__file__=p,__name__='__main__'))"
$arguments='-I -S -B -c "'+$code+'" "'+$entry+'"'

function New-ContinuationPlan {
    $triggers=@(foreach ($slot in $slots) { New-ScheduledTaskTrigger -Once -At ([datetime]$slot) })
    $logon=New-ScheduledTaskTrigger -AtLogOn -User $sid
    $logon.StartBoundary=$start
    $triggers+=$logon
    foreach ($item in $triggers) { $item.EndBoundary=$stop }
    $principal=New-ScheduledTaskPrincipal -UserId $sid -LogonType Interactive -RunLevel Limited
    $settings=New-ScheduledTaskSettingsSet -Disable -Hidden -StartWhenAvailable -DontStopIfGoingOnBatteries -AllowStartIfOnBatteries -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 4)
    $step=New-ScheduledTaskAction -Execute $runner -Argument $arguments
    New-ScheduledTask -Action $step -Principal $principal -Settings $settings -Trigger $triggers -Description $owner
}
function Resolve-ContinuationSid([string]$account) {
    if ($account -match '^S-1-') {return $account}
    return ([Security.Principal.NTAccount]::new($account)).Translate([Security.Principal.SecurityIdentifier]).Value
}
function Confirm-ContinuationPlan($plan) {
    if ($plan.Description -cne $owner -or (Resolve-ContinuationSid $plan.Principal.UserId) -ne $sid -or
        $plan.Principal.LogonType -ne 'Interactive' -or $plan.Principal.RunLevel -ne 'Limited' -or
        @($plan.Actions).Count -ne 1 -or $plan.Actions[0].Execute -cne $runner -or
        $plan.Actions[0].Arguments -cne $arguments -or $plan.Actions[0].WorkingDirectory -or
        $plan.Settings.MultipleInstances -ne 'IgnoreNew' -or -not $plan.Settings.Hidden -or
        -not $plan.Settings.StartWhenAvailable -or @($plan.Triggers).Count -ne 5) { throw 'Task definition drift' }
    $expected=@($slots)+@($start)
    foreach ($item in $plan.Triggers) {
        $at=([DateTime]$item.StartBoundary).ToString('yyyy-MM-ddTHH:mm:ss')
        if ($at -notin $expected -or ([DateTime]$item.EndBoundary) -ne ([DateTime]$stop) -or
            -not $item.Enabled -or $item.Repetition.Interval) { throw 'Task schedule drift' }
        $expected=@($expected | Where-Object { $_ -ne $at })
        if ($at -eq $start) {
            if ($item.CimClass.CimClassName -ne 'MSFT_TaskLogonTrigger' -or
                (Resolve-ContinuationSid $item.UserId) -ne $sid) { throw 'Logon trigger drift' }
        } elseif ($item.CimClass.CimClassName -ne 'MSFT_TaskTimeTrigger') { throw 'Time trigger drift' }
    }
}
if ($Action -in @('Preview','Arm')) {
    if ((Get-FileHash -LiteralPath $entry -Algorithm SHA256).Hash -ne $pin) {throw 'Entry pin mismatch'}
    $plan=New-ContinuationPlan
    Confirm-ContinuationPlan $plan
    if ($plan.Settings.Enabled) {throw 'Expected disabled plan'}
    if ($Action -eq 'Preview') {
        'PREVIEW_OK / 2026-12-23 KST / 22:53 22:58 23:36 23:45 + logon / hidden / no registration'
        return
    }
}
$task=Get-ScheduledTask -TaskName $name -TaskPath '\' -ErrorAction SilentlyContinue
if ($task) { Confirm-ContinuationPlan $task }
if ($Action -eq 'Arm') {
    if ($task -and $task.Settings.Enabled) {throw 'Already armed; inspect Status'}
    & $python -I -S -B -c ($code.Replace("'tick'","'ready'")) $entry
    if ($LASTEXITCODE -ne 0) {throw 'Authenticated readiness required'}
    if (-not $task) {
        Register-ScheduledTask -TaskName $name -TaskPath '\' -InputObject $plan | Out-Null
        $task=Get-ScheduledTask -TaskName $name -TaskPath '\'
        Confirm-ContinuationPlan $task
        if ($task.Settings.Enabled) {throw 'Expected disabled staging'}
    }
    if ((Get-Date) -ge [datetime]$start) {throw 'Signing window reached'}
    Enable-ScheduledTask -InputObject $task | Out-Null
} elseif ($Action -eq 'Disable' -and $task) {
    Disable-ScheduledTask -InputObject $task | Out-Null
}
if (-not $task) { 'NOT_ARMED'; return }
$result=Get-ScheduledTask -TaskName $name -TaskPath '\'
Confirm-ContinuationPlan $result
$info=Get-ScheduledTaskInfo -TaskName $name -TaskPath '\'
[PSCustomObject]@{State=[string]$result.State;Enabled=$result.Settings.Enabled;Hidden=$result.Settings.Hidden;
    LastResult=$info.LastTaskResult;NextRun=$info.NextRunTime;LastRun=$info.LastRunTime}
