#Requires -Version 7.0
[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
if ([Console]::IsInputRedirected -or $Host.Name -ne 'ConsoleHost') {
    throw 'Use an interactive private operator console.'
}
$repo = (Resolve-Path (Join-Path $PSScriptRoot '../../..')).Path
$sshDir = Join-Path $env:USERPROFILE '.ssh/atstudio-iwinv'
$pin = Join-Path $sshDir 'known_hosts.first-host'
$ssh = Join-Path $env:SystemRoot 'System32/OpenSSH/ssh.exe'
if ((Get-FileHash -LiteralPath $pin).Hash -cne ((Get-Content -LiteralPath (Join-Path $env:LOCALAPPDATA 'ATStudio/Private/routing-pins/ssh-host-file.sha256') -Raw).Trim().ToUpperInvariant())) {
    throw 'Unexpected host pin. No credentials loaded.'
}
$entry = (Get-Content -LiteralPath $pin -Raw).Trim()
if ($entry -cnotmatch '^([0-9.]+) ssh-ed25519 [A-Za-z0-9+/]+={0,2}$') { throw 'Invalid dedicated pin' }
$destination = 'atadmin@' + $Matches[1]
# Only fixed paths and SHA-256 digests are interpolated into the remote command.
$files = [ordered]@{
    'runtime.py' = (Join-Path $repo 'deploy/single-vps/mail-trial/runtime.py')
    'mail_lifecycle.py' = (Join-Path $PSScriptRoot 'mail_lifecycle.py')
    'classes/DomainTrialSend.class' = (Join-Path $repo 'build/wi003-sender-classes/DomainTrialSend.class')
    'classes/SensTrialSubmit.class' = (Join-Path $repo 'build/wi003-sender-classes/SensTrialSubmit.class')
}
$checks = foreach ($file in $files.Keys) {
    $hash = (Get-FileHash -LiteralPath $files[$file]).Hash.ToLowerInvariant()
    "sha256sum /opt/atstudio/mail-trial/$file | cut -d ' ' -f1 | grep -Fxq $hash"
}
$cmd = ($checks -join ' && ') + ' && exec sudo -n /usr/bin/python3 -B /opt/atstudio/mail-trial/runtime.py send-console'
$start = [Diagnostics.ProcessStartInfo]::new()
$start.FileName = $ssh
$start.UseShellExecute = $false
$start.RedirectStandardInput = $true
$start.RedirectStandardOutput = $true
foreach ($arg in @('-F','NUL','-T','-o','BatchMode=yes','-o','IdentitiesOnly=yes',
                   '-o','ForwardAgent=no','-o','ClearAllForwardings=yes','-o','StrictHostKeyChecking=yes',
                   '-o','UpdateHostKeys=no','-o','HostKeyAlgorithms=ssh-ed25519',
                   '-o','GlobalKnownHostsFile=NUL','-o',('UserKnownHostsFile="' + $pin.Replace('\','/') + '"'),
                   '-o','ConnectTimeout=10','-i',(Join-Path $sshDir 'id_ed25519'),$destination,$cmd)) {
    $start.ArgumentList.Add($arg)
}
$child = [Diagnostics.Process]::Start($start)
try {
    $ready = $child.StandardOutput.ReadLineAsync()
    if (!$ready.Wait(40000) -or $ready.Result -cne 'WI003 READY 3') {
        throw 'Server worker not ready. No credentials loaded.'
    }
    Write-Host 'The pinned ATStudio server will submit 3 trial messages to the verified test inbox.'
    Write-Host 'The one-shot sender receives the SENS sender key in memory through SSH. It does not store it.'
    if ((Read-Host 'Type SEND') -cne 'SEND') { return }
    $service = $env:NCP_MAIL_SERVICE_ID
    if (!$service) { $service = Read-Host 'SENS project service ID' }
    $idHash = [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData([Text.Encoding]::UTF8.GetBytes($service)))
    if ($idHash -cne ((Get-Content -LiteralPath (Join-Path $env:LOCALAPPDATA 'ATStudio/Private/routing-pins/service.sha256') -Raw).Trim().ToUpperInvariant())) { throw 'Unexpected project' }
    $reference = Join-Path $env:LOCALAPPDATA 'ATStudio/Private/sens-mail-sender.credential.xml'
    $keys = [Net.NetworkCredential]::new('',(Import-Clixml -LiteralPath $reference)).Password | ConvertFrom-Json
    if ($keys.Count -ne 2 -or !$keys[0] -or !$keys[1]) { throw 'Invalid sender reference' }
    $pipe = $child.StandardInput.BaseStream
    foreach ($value in @($service,$keys[0],$keys[1],'SEND')) {
        $bytes = [Text.Encoding]::UTF8.GetBytes($value)
        try {
            if ($bytes.Length -lt 1 -or $bytes.Length -gt 512) { throw 'Invalid field length' }
            $pipe.Write([BitConverter]::GetBytes([Net.IPAddress]::HostToNetworkOrder($bytes.Length)))
            $pipe.Write($bytes)
        } finally { [Array]::Clear($bytes,0,$bytes.Length) }
    }
    $pipe.Flush()
    $child.StandardInput.Close()
    $output = $child.StandardOutput.ReadToEndAsync()
    if (!$child.WaitForExit(115000)) { throw 'Outcome unknown. Reconcile before any retry.' }
    if ($child.ExitCode -ne 0) { throw 'Submission incomplete. Reconcile the existing claims.' }
    $lines = @($output.Result.TrimEnd() -split '\r?\n')
    if (($lines -join '|') -cne 'Stage 1 provider accepted|Stage 2 provider accepted|Stage 3 provider accepted') {
        throw 'Unexpected receipts. Reconcile before any retry.'
    }
    $lines | ForEach-Object { Write-Output $_ }
} finally {
    $child.StandardInput.Close()
    if (!$child.HasExited) { $child.Kill() }
    $child.Dispose()
}
