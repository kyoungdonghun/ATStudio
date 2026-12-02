#Requires -Version 7.0
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$CandidateJar,
    [Parameter(Mandatory)][ValidatePattern('^[a-fA-F0-9]{64}$')][string]$JarSha256,
    [Parameter(Mandatory)][ValidatePattern('^[a-fA-F0-9]{64}$')][string]$ReviewSha256,
    [Parameter(Mandatory)][ValidatePattern('^\d{4}-\d{2}-\d{2}$')][string]$UsageDate,
    [Parameter(Mandatory)][ValidateRange(0,994)][int]$MonthUsed,
    [switch]$MailOnly,
    [switch]$DryRun
)
$ErrorActionPreference = 'Stop'
$interactiveConsole = $Host.Name -eq 'ConsoleHost' -and ![Console]::IsInputRedirected -and ![Console]::IsOutputRedirected
if (!$DryRun -and !$interactiveConsole) {
    throw '전용 운영자 콘솔에서 실행해 주세요.'
}
$phase = 'Python 실행 파일 확인'
$outcome = 1
try {
    # The application alias and the Python install manager can both be on PATH.
    # Resolve one concrete interpreter, keeping Windows Store aliases out of the selection.
    $runtime = Get-Command python.exe -CommandType Application | Where-Object {
        $_.Source -notlike '*\Microsoft\WindowsApps\*'
    } | Select-Object -First 1
    if (!$runtime) { throw 'RUNTIME_MISSING' }
    $python = & $runtime.Source -I -B -c 'import sys; assert sys.version_info >= (3, 9); print(sys.executable)'
    if ($LASTEXITCODE -or $python -isnot [string] -or ![IO.Path]::IsPathFullyQualified($python) -or
        !(Test-Path -LiteralPath $python -PathType Leaf)) { throw 'RUNTIME_INVALID' }
    $phase = '후보 파일 및 검토 해시 확인'
    $runner = Join-Path $PSScriptRoot 'billing_notice_trial.py'
    $verified = @('--jar',(Resolve-Path -LiteralPath $CandidateJar).Path,'--sha256',$JarSha256,'--review-sha256',$ReviewSha256)
    if ($DryRun) {
        if (!$MailOnly) {
            & $python -I -B $runner toss-dry @verified
            if ($LASTEXITCODE) { throw 'TOSS_DRY_FAILED' }
        }
        & $python -I -B $runner sens-dry @verified
        exit $LASTEXITCODE
    }
    $tossExit = 0
    $tossResult = 'SKIPPED'
    if (!$MailOnly) {
        $phase = '토스 TEST'
        Write-Host '토스 시험은 격리된 예제 카드로 1,000원 TEST 승인·환불을 수행합니다. 실제 출금은 없습니다.'
        if ((Read-Host '새 빌링 상점용 TEST 시크릿 키가 준비되었다면 TEST를 입력하세요. Enter는 건너뜁니다') -ceq 'TEST') {
            & $python -I -B $runner toss-test @verified
            $tossExit = $LASTEXITCODE
            $tossResult = if ($tossExit) { 'UNCONFIRMED' } else { 'CHECK_PRIVATE_RECEIPTS' }
            if ($tossExit) { Write-Host '토스 TEST 상태를 확인하세요. 같은 불명 거래를 반복하지 않습니다.' }
        }
    }
    $phase = '지정 Gmail 메일 시험'
    Write-Host '지정 Gmail에 합성 판매 안내 메일 6종을 시험합니다.'
    & $python -I -B $runner sens-send @verified --usage-date $UsageDate --month-used $MonthUsed
    $mailExit = $LASTEXITCODE
    $mailResult = if ($mailExit) { 'UNCONFIRMED' } else { 'CHECK_PRIVATE_RECEIPTS' }
    if ($mailExit) { Write-Host '발송 전 예약과 접수 결과를 확인해 주세요. 결과가 불명확한 시도는 보존됩니다.' }
    $phase = '시험별 실행 결과 기록'
    $directory = Join-Path $env:LOCALAPPDATA 'ATStudio/Private/wi009-console-20261201'
    [void][IO.Directory]::CreateDirectory($directory)
    $receipt = [ordered]@{ Toss=$tossResult; TossExit=$tossExit; Mail=$mailResult; MailExit=$mailExit;
        CompletedUTC=[DateTime]::UtcNow.ToString('o') }
    $file = Join-Path $directory ([Guid]::NewGuid().ToString('N') + '.json')
    [IO.File]::WriteAllText($file, ($receipt | ConvertTo-Json -Compress))
    Write-Host "Toss TEST $tossResult · SENS $mailResult"
    $outcome = if ($tossExit) { $tossExit } else { $mailExit }
} catch {
    Write-Host "시험을 중단했습니다. 실패 단계 [$phase]. 콘솔의 직전 진단과 기존 접수 기록을 확인해 주세요."
}
if ($outcome -and $interactiveConsole -and !$DryRun) {
    [void](Read-Host '확인을 마친 뒤 Enter를 누르면 창이 닫힙니다')
}
exit $outcome
