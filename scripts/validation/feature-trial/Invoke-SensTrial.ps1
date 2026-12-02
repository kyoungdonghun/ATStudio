#Requires -Version 7.0
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$MessageDirectory,
    [ValidateSet(1,2,3)][int[]]$Stages = @(1,2,3),
    [switch]$OperatorSend
)
$ErrorActionPreference = 'Stop'
if ($Stages.Count -lt 1 -or ($Stages | Select-Object -Unique).Count -ne $Stages.Count) { throw 'Invalid stages' }
$root = (Resolve-Path (Join-Path $PSScriptRoot '../../..')).Path
$jar = Join-Path $root 'build/WI-20261124-ATS-009/gradle/libs/ATStudio-0.0.1-SNAPSHOT.jar'
if ((Get-FileHash $jar).Hash -ne '0636BAC94982D18D39E64F602EB4435E3DC45E319BA66BEA7EE4A5F498916AE1') { throw 'Unexpected app JAR' }
$private = Join-Path $env:LOCALAPPDATA 'ATStudio/Private'
$source = (Resolve-Path -LiteralPath $MessageDirectory).Path
$dirItem = Get-Item -LiteralPath $source
if ($dirItem.Parent.FullName -ne [IO.Path]::TrimEndingDirectorySeparator([IO.Path]::GetTempPath()) -or
    $dirItem.Name -notmatch '^ats-sens-message-[0-9a-f]{32}$' -or $dirItem.LinkType) { throw 'Unexpected message directory' }
$owner = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
$acl = Get-Acl -LiteralPath $source
if ($acl.GetOwner([Security.Principal.SecurityIdentifier]).Value -ne $owner -or
    @($acl.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier]) | Where-Object {$_.IdentityReference.Value -ne $owner}).Count) { throw 'Message directory must be owner only' }
function Claim-Stage([string]$Directory,[int]$Stage) {
    # A crash or unknown result leaves this reservation consumed.
    $claim = [IO.File]::Open((Join-Path $Directory "stage-$Stage.claim"), 'CreateNew', 'Write', 'None')
    $claim.Dispose()
}
function Invoke-Stage([string]$Mode,[int]$Stage,[string[]]$Fields) {
    $start = [Diagnostics.ProcessStartInfo]::new()
    $start.FileName = (Get-Command java.exe -CommandType Application).Source
    $start.UseShellExecute = $false
    $start.RedirectStandardInput = $true
    # Never inherit live keys or launcher hooks from a developer environment.
    $start.Environment.Clear()
    $start.Environment['SystemRoot'] = $env:SystemRoot
    $start.Environment['LOCALAPPDATA'] = $env:LOCALAPPDATA
    $start.Environment['TEMP'] = [IO.Path]::GetTempPath()
    $start.Environment['TMP'] = $start.Environment['TEMP']
    foreach ($a in @("-Dloader.path=$classes",'-Dloader.main=SensTrialSubmit','-cp',$jar,
                      'org.springframework.boot.loader.launch.PropertiesLauncher',$Mode,"$Stage")) { $start.ArgumentList.Add($a) }
    $child = [Diagnostics.Process]::Start($start)
    try {
        $pipe = $child.StandardInput.BaseStream
        foreach ($field in $Fields) {
            $bytes = [Text.Encoding]::UTF8.GetBytes($field)
            $length = [BitConverter]::GetBytes([Net.IPAddress]::HostToNetworkOrder($bytes.Length))
            $pipe.Write($length); $pipe.Write($bytes)
        }
        $pipe.Flush(); $child.StandardInput.Close()
        if (!$child.WaitForExit(30000)) { $child.Kill(); throw 'Trial outcome unknown' }
        if ($child.ExitCode -ne 0) { throw 'Trial check or provider acceptance unconfirmed' }
    } finally { $child.Dispose() }
}
$classes = Join-Path $source ('worker-' + [Guid]::NewGuid().ToString('N'))
[void][IO.Directory]::CreateDirectory($classes)
try {
    & javac -encoding UTF-8 -d $classes (Join-Path $PSScriptRoot 'SensTrialSubmit.java')
    if ($LASTEXITCODE) { throw 'Worker compile failed' }
    $messages = @{}
    foreach ($stage in $Stages) {
        $item = Get-Item -LiteralPath (Join-Path $source "$stage.json")
        if ($item.LinkType -or $item.Length -gt 16384 -or $item.LastWriteTimeUtc -lt [DateTime]::UtcNow.AddMinutes(-55)) { throw 'Stale or invalid input' }
        $m = Get-Content -LiteralPath $item.FullName -Raw -Encoding utf8 | ConvertFrom-Json
        Invoke-Stage dry $stage @('fixture@example.invalid',$m.subject,$m.html,$m.link,'synthetic','synthetic','ncp:mail:kr:fixture:atstudio-mail')
        $messages[$stage] = $m
        Write-Output "Stage $stage local validation passed"
    }
    if (!$OperatorSend) { return }
    if ([Console]::IsInputRedirected -or $Host.Name -ne 'ConsoleHost') { throw 'Operator console required' }
    $service = $env:NCP_MAIL_SERVICE_ID
    if (!$service) { $service = Read-Host 'SENS project service ID' }
    $hash = [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData([Text.Encoding]::UTF8.GetBytes($service)))
    if ($hash -ne ((Get-Content -LiteralPath (Join-Path $env:LOCALAPPDATA 'ATStudio/Private/routing-pins/service.sha256') -Raw).Trim().ToUpperInvariant())) { throw 'Incorrect project' }
    $state = Join-Path $private 'sens-trial-20261201-claims'
    [void][IO.Directory]::CreateDirectory($state)
    foreach ($claimed in @(1,2,3)) {
        if ((Test-Path -LiteralPath (Join-Path $state "stage-$claimed.claim")) -and
            !(Test-Path -LiteralPath (Join-Path $state "stage-$claimed.accepted"))) { throw 'Earlier submission requires console reconciliation' }
    }
    foreach ($stage in $Stages) { if (Test-Path -LiteralPath (Join-Path $state "stage-$stage.claim")) { throw 'Stage previously claimed; reconcile via console' } }
    if ((Read-Host "Send stages $($Stages -join ',') to the previously confirmed ID 1 inbox? Type SEND") -cne 'SEND') { return }
    $recipient = [Net.NetworkCredential]::new('',(Import-Clixml -LiteralPath (Join-Path $private 'sens-mail-trial-recipient.xml'))).Password
    if ($recipient -notmatch '^[^\s,@;<>]+@[^\s,@;<>]+\.[^\s,@;<>]+$') { throw 'Invalid designated recipient' }
    try {
        $keys = [Net.NetworkCredential]::new('',(Import-Clixml -LiteralPath (Join-Path $private 'sens-mail-sender.credential.xml'))).Password | ConvertFrom-Json
    } catch { throw 'Sender key reference unreadable' }
    if ($keys.Count -ne 2 -or !$keys[0] -or !$keys[1]) { throw 'Invalid key reference' }
    foreach ($stage in $Stages) {
        $m = $messages[$stage]
        if (!(Test-Path -LiteralPath (Join-Path $source "$stage.json")) -or
            (Get-Item -LiteralPath (Join-Path $source "$stage.json")).LastWriteTimeUtc -lt [DateTime]::UtcNow.AddMinutes(-55)) { throw 'Trial expired' }
        Claim-Stage $state $stage
        Invoke-Stage operator $stage @($recipient,$m.subject,$m.html,$m.link,$keys[0],$keys[1],$service)
        [IO.File]::WriteAllText((Join-Path $state "stage-$stage.accepted"),'API_ACCEPTED')
        Write-Output "Stage $stage provider accepted"
    }
} finally {
    $classFile = Join-Path $classes 'SensTrialSubmit.class'
    if ([IO.File]::Exists($classFile)) { [IO.File]::Delete($classFile) }
    [IO.Directory]::Delete($classes,$false)
}
