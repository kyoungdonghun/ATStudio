# WI062. Audit only the caller-provided operator directory and its immediate files.
[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$Path)
$ErrorActionPreference='Stop'
try {
    $check = Join-Path $PSScriptRoot '..\backup\private-custody.ps1'
    if ((& $check -Action Verify -Path $Path) -ne 'PRIVATE_CUSTODY_OK') { throw 'ROOT' }
    $files = @(Get-ChildItem -LiteralPath $Path -Force)
    if ($files.Count -gt 66) { throw 'LIMIT' }
    foreach ($file in $files) {
        if ($file.PSIsContainer -or $file.Name -cnotmatch '^(key\.dpapi|exclusive\.lock|epoch-[0-9]{2}\.dpapi)$') { throw 'FILE' }
        if ((& $check -Action Verify -Path $file.FullName) -ne 'PRIVATE_CUSTODY_OK') { throw 'ACL' }
    }
    'PRIVATE_CUSTODY_OK'
} catch { Write-Output 'PRIVATE_CUSTODY_HOLD'; exit 2 }
