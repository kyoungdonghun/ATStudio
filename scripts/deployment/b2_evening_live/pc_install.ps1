[CmdletBinding()]
param([ValidateSet('Preview','Arm','Status','Disable')][string]$Action='Status')
$ErrorActionPreference='Stop'
$name='ATStudio - B2 Evening 20261213'
$owner='ATStudio B2 monitor WI081 / ats-b2e-20261213'
$cutoff='2026-12-31T23:50:00'
$first=[DateTime]::new(2026,12,13,0,0,0,[DateTimeKind]::Local)
if ((Get-TimeZone).Id -ne 'Korea Standard Time') { throw 'KST clock required' }
$sid=[Security.Principal.WindowsIdentity]::GetCurrent().User.Value
$python=(& python -I -S -B -c 'import sys; print(sys.executable)').Trim()
if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $python -PathType Leaf)) {throw 'Python unavailable'}
$runner=Join-Path (Split-Path -Parent $python) 'pythonw.exe'
if (-not (Test-Path -LiteralPath $runner -PathType Leaf)) {throw 'Background Python unavailable'}
$entry=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot 'pc_monitor.py')).Path
$pin=(Get-FileHash -LiteralPath $entry -Algorithm SHA256).Hash.ToLowerInvariant()
# Run the exact checked bytes with a fixed action under the existing interactive user.
$code="import sys,hashlib,pathlib;p=sys.argv[1];b=pathlib.Path(p).read_bytes();sys.argv=[p,'tick'];sys.exit(76) if hashlib.sha256(b).hexdigest()!='$pin' else exec(compile(b,p,'exec'),dict(__file__=p,__name__='__main__'))"
$arguments='-I -S -B -c "'+$code+'" "'+$entry+'"'
function New-AtstudioEveningPlan {
    $triggers=@()
    for($i=0;$i -lt 7;$i++) {
        $day=$first.AddDays($i)
        foreach($minute in @(53,58)) {
            $triggers += New-ScheduledTaskTrigger -Once -At $day.AddHours(22).AddMinutes($minute)
        }
    }
    $triggers += New-ScheduledTaskTrigger -Once -At $first.AddHours(23).AddMinutes(35) -RepetitionInterval (New-TimeSpan -Hours 1) -RepetitionDuration (New-TimeSpan -Days 18)
    $triggers += New-ScheduledTaskTrigger -AtLogOn -User $sid
    foreach($item in $triggers) { $item.EndBoundary=$cutoff }
    $principal=New-ScheduledTaskPrincipal -UserId $sid -LogonType Interactive -RunLevel Limited
    $settings=New-ScheduledTaskSettingsSet -Disable -Hidden -StartWhenAvailable -DontStopIfGoingOnBatteries -AllowStartIfOnBatteries -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 20)
    $step=New-ScheduledTaskAction -Execute $runner -Argument $arguments
    return New-ScheduledTask -Action $step -Principal $principal -Settings $settings -Trigger $triggers -Description $owner
}
function Confirm-AtstudioEveningPlan($plan) {
    $who=$plan.Principal.UserId
    if ($who -notmatch '^S-1-') {
        $who=([Security.Principal.NTAccount]::new($who)).Translate([Security.Principal.SecurityIdentifier]).Value
    }
    if($plan.Description -cne $owner -or $who -ne $sid -or @($plan.Actions).Count -ne 1 -or
       $plan.Actions[0].Execute -cne $runner -or $plan.Actions[0].Arguments -cne $arguments -or
       $plan.Principal.LogonType -ne 'Interactive' -or $plan.Principal.RunLevel -ne 'Limited' -or
       $plan.Settings.MultipleInstances -ne 'IgnoreNew' -or -not $plan.Settings.Hidden -or
       -not $plan.Settings.StartWhenAvailable -or @($plan.Triggers).Count -ne 16) {throw 'Task ownership or definition drift'}
    $slots=@()
    foreach ($item in $plan.Triggers) {
        if (-not $item.EndBoundary -or [DateTime]$item.EndBoundary -ne [DateTime]$cutoff -or -not $item.Enabled) {throw 'Unexpected task boundary'}
        if ($item.StartBoundary) {
            $slots += ([DateTime]$item.StartBoundary).ToString('yyyy-MM-ddTHH:mm:ss')
        } elseif ($item.CimClass.CimClassName -ne 'MSFT_TaskLogonTrigger') {throw 'Unexpected logon definition'}
    }
    if ($slots.Count -ne 15 -or $slots -notcontains '2026-12-13T23:35:00' -or
        @($plan.Triggers | Where-Object { $_.Repetition.Interval -in @('PT1H','PT60M') }).Count -ne 1) {throw 'Poll schedule drift'}
    for ($i=0;$i -lt 7;$i++) {
        $day=$first.AddDays($i).ToString('yyyy-MM-dd')
        if ($slots -notcontains ($day+'T22:53:00') -or $slots -notcontains ($day+'T22:58:00')) {throw 'Issue schedule drift'}
    }
}
if ($Action -eq 'Preview') {
    $plan=New-AtstudioEveningPlan
    Confirm-AtstudioEveningPlan $plan
    if ($plan.Settings.Enabled) {throw 'Preview not disabled'}
    Write-Output 'PREVIEW_OK / hidden / 7 days / 16 triggers / no registration'
    return
}
$task=Get-ScheduledTask -TaskName $name -TaskPath '\' -ErrorAction SilentlyContinue
if ($task) { Confirm-AtstudioEveningPlan $task }
if ($Action -eq 'Arm') {
    if ($task -and $task.Settings.Enabled) {throw 'Already armed; inspect Status'}
    & $python -I -S -B $entry ready
    if ($LASTEXITCODE -ne 0) {throw 'Authenticated baseline and readiness required'}
    if (-not $task) {
        $plan=New-AtstudioEveningPlan
        Confirm-AtstudioEveningPlan $plan
        if ($plan.Settings.Enabled) {throw 'Not staged disabled'}
        Register-ScheduledTask -TaskName $name -TaskPath '\' -InputObject $plan | Out-Null
        $task=Get-ScheduledTask -TaskName $name -TaskPath '\'
        Confirm-AtstudioEveningPlan $task
        if ($task.Settings.Enabled) {throw 'Expected disabled'}
    }
    Enable-ScheduledTask -InputObject $task | Out-Null
    Start-ScheduledTask -TaskName $name -TaskPath '\'
}
if ($Action -eq 'Disable' -and $task) { Disable-ScheduledTask -InputObject $task | Out-Null }
$result=Get-ScheduledTask -TaskName $name -TaskPath '\' -ErrorAction SilentlyContinue
if ($result) {
    Confirm-AtstudioEveningPlan $result
    $info=Get-ScheduledTaskInfo -TaskName $name -TaskPath '\'
    [PSCustomObject]@{State=[string]$result.State;Enabled=$result.Settings.Enabled;Hidden=$result.Settings.Hidden;
       LastResult=$info.LastTaskResult;NextRun=$info.NextRunTime;LastRun=$info.LastRunTime}
} else { 'NOT_ARMED' }

