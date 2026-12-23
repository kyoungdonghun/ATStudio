# Evidence Pack WI-20261220-ATS-135

## Scope, ownership and references

QA integration on local Windows, 2026-12-20 KST, main 207627434fa350a8908f9d4eb02d1115a9ce9496 with uncommitted changes. [REQ-031](../user/REQ-20261220-ATS-031.md), [handoff](WI-20261220-ATS-135-handoff.md), [summary](../user/WI-20261220-ATS-135-summary.md). Original steps 15 and 16, WI121 synthesis. Step 18 remains on hold.

MA context follows the handoff. Tier 0 docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md. Tier 1 docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md. Tier 2 docs/index.md, docs/templates/eval-report-template.md and .agents/skills/react-best-practices/AGENTS.md. Earlier WI057–100, [WI117](WI-20261220-ATS-117-evidence-pack.md), [WI124](WI-20261220-ATS-124-evidence-pack.md). Inputs WI128, WI130, WI132, WI133, WI134, WI136, WI137, WI139 and WI140.

## Baseline and first pricing run

The unpinned [pair checker](../../scripts/validation/sales_pair_check.py#L60) produced all four WI124 digests before rebuilding. Preserved the JAR, compiler reference classes and web output under build/wi135-baseline. Get-FileHash confirmed the copied JAR 5c1cc4a705970e4fa0a3c789568170f281d9c871958cfeddb4768023eb026d01. WI124 web 1de03d3d895be90d48bcbe4e2ac62aafd1cf1412ffaab43725f5a0b56092b8df. SQL and route hashes stayed unchanged throughout.

Offline Gradle bootJar and Vite sales-storefront passed. ZIP comparison against the baseline included QuestionRepository and QuestionService, SalesTestReceipt and SalesTestConfirmation, billing notice handling and PC classes. Compiler count rose from 794 to 803. First JAR bd3689543f9c60adebc843008474fd4dcb7f31d2418c449e0bab22de9dfab901 matched Get-FileHash and all four explicit pins before testing. First web and both data pins match the final command below. [Restart](../../scripts/validation/sales_read_restart.py) unit checks 4/4, two boots 15.776 and 16.897 seconds to listener, 48 successful reads and two logins in 35.89 seconds, CLEAN. [Control restore](../../scripts/validation/sales_control_restore.py#L44) passed on 62 business tables, one control table and four files with eight damage rejections plus missing launch files, release and UUID mismatches, CLEAN.

## Local relay regression and repair

MA reported WinError 10053 while waiting for HTTP 413 for 16,385 bytes in one of 55 tests. The original [member write test](../../scripts/validation/test_sales_storefront_relay.py#L140) passed 60 isolated iterations here. A new deterministic [body consumption test](../../scripts/validation/test_sales_storefront_relay.py#L154) failed before repair with 0 != 16385. Fixing only 413 produced a WinError 10053 on a two-byte text/plain 403 in one of 60 iterations. This points to unread data at close, without a packet trace establishing the precise OS cause.

[Relay.reject](../../scripts/validation/sales_storefront_relay.py#L115) sends the original denial immediately and discards up to 32 KiB over at most a 250 ms read budget before close. Only one numeric Content-Length and no transfer encoding qualify. No upstream requests, retries or relaxed status assertions. This limits mitigation for larger or delayed uploads. The accepted JSON maximum stays 16,384 bytes. Tests also cover the exact allowed maximum, malformed, ambiguous, timed out and oversized bodies.

After covering both 403 and 413, 60/60 isolated iterations passed. Reproduce by constructing a unittest.TestSuite of 60 StorefrontRelayTest('test_member_and_payment_writes_keep_journey_contract') instances with scripts/validation on sys.path. Storefront relay 35/35 and sales validation 57/57 passed including the two new tests. The first browser process had already imported the earlier relay. The final browser run uses the corrected code.

## Final build and verification

All five initial Chrome scenarios passed. The initial post-check then failed with "no compiled classes" under build/sales-journey18-java/classes/java/main. Get-FileHash still matched the first pricing JAR. A different Gradle profile ran in the same workspace, consistent with WI117. No deletion trace proves the cause. Kept the first JAR in build/wi135-pre139. No substitute reference tree was used to pass the failed check.

WI139 changed three Java sources shared in the release build. After confirmation from WI139 and preservation of the PC build, ran one more offline pricing bootJar with a dedicated project cache. Comparing all ZIP entry payloads against the first pricing JAR identified only SalesPcAccess, SalesPcTest and its VerificationSender, SalesTestConfirmation and its $1 and $Attempt classes. The storefront sources did not change after Vite. [SalesRelease](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesRelease.java#L21) selects the journey entry for these tests. Packaging PC classes does not exercise PC confirmation. WI139 independently reported matching all 803 compiler classes across both profiles and PC archive.

At 23:52 KST, Get-FileHash and the [checker](../../scripts/validation/sales_pair_check.py#L60) agreed on the final JAR. [Restart PIN](../../scripts/validation/sales_read_restart.py#L20) accepts only the final literal. Script SHA-256 36c7c5d58db088084f897dfbdb4eff872757f9a1434484636b48c2ed424c84e7. Saved JAR, compiler reference and web tree in build/wi135-final. Verified the copied JAR hash and compared file maps byte for byte for its 803 classes against both compiler trees and all 156 disk files against Vite output. The relay serves 155 files. Five SQL resources and 132 allowed routes out of 171 matched. 39 remain held.

## Reproduction

Use local JDK, cached Gradle dependencies, frontend node_modules, Chrome, Playwright, MySQL, FFmpeg and exclusive loopback ports 18083 and 18084. Preserve the matching snapshots before any subsequent build. Use PowerShell from the project root. Run the Vite build once. The initial Java build omitted the project cache flag. Run the final commands on the corresponding sources. Stop on any discrepancy.

~~~powershell
$env:ATS_STOREFRONT_PRICING='18'
$env:ATS_SALES_RELEASE_ID='ats-local-18-20261220'
$env:PLAYWRIGHT_MODULE=Join-Path $env:LOCALAPPDATA 'npm-cache/_npx/e41f203b7505f1fb/node_modules/playwright-core'

.\gradlew.bat --offline --project-cache-dir build/wi135-pricing-project-cache -PsalesRelease=true --max-workers=2 bootJar
if ($LASTEXITCODE) {exit 1}
Push-Location frontend
.\node_modules\.bin\vite.cmd build --mode sales-storefront
Pop-Location
if ($LASTEXITCODE) {exit 1}
Get-FileHash build/sales-journey18-java/libs/*sales-release.jar
python -B scripts/validation/sales_pair_check.py
python -B scripts/validation/sales_pair_check.py --jar-sha256 6b8968b1b30ceab3e9501d18f397dbced2ff259a6967a0377d5b761310a36c0a --web-sha256 1e336bf37d0109a696cbf816e0d4ed5fdf9e3711da24a838c797bc60130b016f --sql-sha256 a3e48d573c644e85534ac56cab55f37a1828de65f5a18f6e01a1b98c2fb49c11 --manifest-sha256 c7c4e08b1550de854ae2626cd8b886252971ea6be6f68468098c1c45ef0e7f3e
if ($LASTEXITCODE) {exit 1}
python -B -m unittest discover -s scripts/validation -p "test_sales_*.py"
if ($LASTEXITCODE) {exit 1}
python -B -u scripts/validation/sales_read_restart.py
if ($LASTEXITCODE) {exit 1}
python -B -u scripts/validation/sales_control_restore.py
if ($LASTEXITCODE) {exit 1}
foreach($case in 'monthly-withdrawal','monthly-resume','annual-resume','monthly-renew','annual-renew') {
    Get-Date
    python -B -u scripts/validation/sales_storefront_browser.py $case
    if ($LASTEXITCODE) {exit 1}
    Get-Date
}
if ($LASTEXITCODE) {exit 1}
python -B scripts/validation/sales_pair_check.py --jar-sha256 6b8968b1b30ceab3e9501d18f397dbced2ff259a6967a0377d5b761310a36c0a --web-sha256 1e336bf37d0109a696cbf816e0d4ed5fdf9e3711da24a838c797bc60130b016f --sql-sha256 a3e48d573c644e85534ac56cab55f37a1828de65f5a18f6e01a1b98c2fb49c11 --manifest-sha256 c7c4e08b1550de854ae2626cd8b886252971ea6be6f68468098c1c45ef0e7f3e
~~~

## Final direct observations

From 23:53:04 KST, 57/57 tests passed. Two boots on one migrated fixture took 15.483 and 16.439 s to listen. Three concurrent readers each sent eight requests per boot. Read bytes 8,136 per boot and login bytes 499 each. Read p50/p95/max 24.77/87.99/110.66 and 34.89/116.09/142.03 ms. Login 669.25 and 727.47 ms. Stable fixture and JAR, 35.318 s excluding setup and disposal. PASS CLEAN.

Control restore rerun CLEAN. Verified 62 business tables, one control table, data, generators and four files in the disposable instance. Rejected eight damaged inputs, incomplete launch pairs, incorrect release and server identity. This drill uses the release ID without starting the JAR.

[Chrome assertions](../../scripts/validation/sales_storefront_browser.py#L373) ran against isolated disposable fixtures. Each invocation printed the final JAR digest. Each observed subscription 403 and foreign license 404.

| Case | KST start–finish | Direct observations |
| --- | --- | --- |
| monthly-withdrawal | 23:54:18–23:55:10 | One private ticket and one answer, three inquiry notices, unchanged purchase. Review remains in progress. |
| monthly-resume | 23:55:10–23:56:07 | One mock charge, payment and cancellation notices, unchanged paid license after reactivation. |
| annual-resume | 23:56:07–23:57:05 | Same one-charge and license checks for annual purchase. |
| monthly-renew | 23:57:05–23:57:52 | Two mock approvals including initial purchase, two pending notices, one UUID, two periods. |
| annual-renew | 23:57:52–23:58:39 | Same checks for annual renewal. |

All five passed on December 20 before midnight KST. Final four-pin comparison matched before and after the run, exit 0.

## Risks, rollback and follow-up

Keep WI124 records intact. To revert, restore its matching JAR, web output and compiler tree together with its historical PIN and reverse only this WI's relay and test changes. Compare the restored inputs to the original evidence before use. Subsequent builds can invalidate local reference trees. Repeat all checks for new digests. Never infer a new allowed PIN automatically.

Synthetic pricing only. No live billing, SMTP, PC confirmation, operator action, scheduler, real withdrawal or deletion, production restore, crash recovery, capacity or deployment claim. Serial browser checks do not prove concurrent inquiry handling. WI128 owns concurrency evidence. WI121 owns the next synthesis.
