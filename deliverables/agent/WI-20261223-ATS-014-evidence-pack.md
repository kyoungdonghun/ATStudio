# Evidence Pack · WI-20261223-ATS-014

## Summary and scope

2026-12-23 KST · qa-integ · Windows worktree · [handoff](WI-20261223-ATS-014-handoff.md) · [summary](../user/WI-20261223-ATS-014-summary.md)

Rebuild the local pricing journey and storefront for registration and plan changes. Compare the actual package with compiler output, resources, paired web tree and prior archive. Exercise the pair on disposable synthetic fixtures.

## Reference documents

Injected pointers under `.claude/config/context-injection-rules.json`, qa-integ, required tiers [0, 1], integration validation.

| Tier | Sources | Purpose |
| --- | --- | --- |
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` | Scope and evidence |
| 1 | `docs/policies/{security-policy,quality-gates}.md`, `docs/architecture/system-design.md` | Boundaries and review |
| 2 | `docs/index.md#current-decision-entry`, `.agents/skills/react-best-practices/AGENTS.md`, `docs/standards/frontend-standards.md` | Current context and UI |
| 2 | [REQ](../user/REQ-20261223-ATS-001.md), [prior REQ](../user/REQ-20261220-ATS-031.md), [WI121](../user/WI-20261220-ATS-121-summary.md), [WI135](WI-20261220-ATS-135-evidence-pack.md) | Approval and historical pair |
| 2 | [WI006](WI-20261223-ATS-006-evidence-pack.md), [WI007](WI-20261223-ATS-007-evidence-pack.md), [WI009](WI-20261223-ATS-009-evidence-pack.md) | Registration, storefront and mixed reads |

## Evidence pointers and package checks

- [Build](../../build.gradle#L216) extends the PC profile's LF filter for application.yml and empty directory exclusion to the pricing build. Source configuration unchanged. Offline Gradle 9.3.0 bootJar took 16 seconds, four tasks executed. Local Vite sales-storefront took 3.70 seconds. Both succeeded.
- [Pair check](../../scripts/validation/sales_pair_check.py#L60) compared the 803 compiled classes, five SQL files, pricing route bytes, release marker, ID and start class. The relay validated the route set, HTML entry and complete lazy import graph. 132 of 171 API signatures allowed by this manifest, 39 held. No access expansion.
- Independently compared Python ZipFile payload maps by full path, excluding directory entries. Relative to WI135, changes comprised SalesJourney, SalesPcAccess, AuthController, RegisterRequest, EmailVerificationToken, EmailVerificationTokenRepository, EmailService, UserService and six OAuth2Service class files. The only other payload change was application.yml, identical after CRLF to LF normalization. Removed empty entries under BOOT-INF/classes were templates/, db/ and db/manual/. The PC JAR `2ebbbb2b5ee5db1fe0ff8357c62035d4f5ae44dbf1118ac0c6e7d82e3d1fc98e` matched all 803 pricing class files byte for byte.
- Saved the JAR, compiler tree and 156 web files in `build/wi20261223-014-final`. Compared all paths and bytes to live build outputs. The web digest covers the 155 served files, excluding the separately checked release-id.txt. Recomputed the archived WI135 digest over its 155 served files and checked its 803 archived classes against its JAR. The old web digest stayed `1e336bf37d0109a696cbf816e0d4ed5fdf9e3711da24a838c797bc60130b016f`.
- [Restart](../../scripts/validation/sales_read_restart.py#L20) now selects a folder and literal digest together in run(). Verified the pair before changing this pin. The default accepts the new JAR. Only run(archive=True) selects build/wi135-final with `6b8968b1b30ceab3e9501d18f397dbced2ff259a6967a0377d5b761310a36c0a`. An in-memory cross-check supplied the opposite digest via unittest.mock.patch on digest, mocked an idle listener and made fixture creation raise AssertionError. Both modes stopped with revalidate package before fixture creation. Real archive boot evidence remains in WI009.

## Commands and tests

From project root in PowerShell with cached JDK 17, Gradle dependencies, frontend node_modules, Playwright, Chrome, local MySQL and FFmpeg. Reserve 18083 and 18084 on loopback. The initial pair inspection omitted the four pins. Repeat the pinned comparison after scenarios. Use the new harness only after package verification.

~~~powershell
$env:ATS_STOREFRONT_PRICING='18'
$env:ATS_SALES_RELEASE_ID='ats-local-18-20261220'
$env:PLAYWRIGHT_MODULE=Join-Path $env:LOCALAPPDATA 'npm-cache/_npx/e41f203b7505f1fb/node_modules/playwright-core'
.\gradlew.bat --offline --project-cache-dir build/wi20261223-014-pricing-cache -PsalesRelease=true --max-workers=2 bootJar
if ($LASTEXITCODE) {exit 1}
Push-Location frontend
.\node_modules\.bin\vite.cmd build --mode sales-storefront
Pop-Location
if ($LASTEXITCODE) {exit 1}
Get-FileHash build/sales-journey18-java/libs/*.jar
python -B scripts/validation/sales_pair_check.py --jar-sha256 74b12337b6163f620f2c291d2466ad38bfb017772eeb907258a9e1313a2e2c62 --web-sha256 5681827a08ab515a095e9a9915e41d4e5d7775094002e46886147c1336fabea9 --sql-sha256 a3e48d573c644e85534ac56cab55f37a1828de65f5a18f6e01a1b98c2fb49c11 --manifest-sha256 c7c4e08b1550de854ae2626cd8b886252971ea6be6f68468098c1c45ef0e7f3e
if ($LASTEXITCODE) {exit 1}
python -B -m unittest discover -s scripts/validation -p test_sales_read_restart.py
if ($LASTEXITCODE) {exit 1}
python -B -u scripts/validation/sales_read_restart.py
if ($LASTEXITCODE) {exit 1}
foreach ($case in 'monthly-withdrawal','annual-renew','mobile','monthly-resume','annual-mobile') {
    Get-Date -Format o
    python -B -u scripts/validation/sales_storefront_browser.py $case
    if ($LASTEXITCODE) {exit 1}
    Get-Date -Format o
}
~~~

### Mixed reads

First invocation at 15:40:28 KST used the pre-WI015 response checks and new pin. Eight offline checks passed. Two boots took 24.701 and 21.662 seconds to listen. Overall GET p50/p95/max in ms were 25.96/164.01/231.99 and 26.79/151.59/184.58. Four logins and 112 GETs in 52.733 seconds excluding setup and disposal, PASS CLEAN. This invocation had already imported the helper when WI015 changed the response checks.

After [WI015](WI-20261223-ATS-015-evidence-pack.md), `python -B -m unittest discover -s scripts/validation -p "test_sales_*.py"` passed 69/69, including local relay checks. The final restart subset passed 10/10. Final harness SHA-256 `9a9e55e4b5375a8561a8aa13e5e1734b15556bca0ccdb99a19e7303a61014f64`. Ran the restart command again at 15:46:39–15:47:47 KST, including exact denial messages and declared length consistency. PASS CLEAN in 42.815 seconds excluding setup and disposal. The pair and local snapshot matched again after disposal.

| Boot | Seconds to listener | USER / ADMIN login ms | GET p50 / p95 / max ms | Final sampled peak JVM working set MiB |
| --- | --- | --- | --- | --- |
| 1 | 19.220 | 661.08 / 79.85 | 28.99 / 202.53 / 240.09 | 767.79 |
| 2 | 17.453 | 612.74 / 82.71 | 24.92 / 151.31 / 186.05 | 786.66 |

Each boot used two logins plus eight waves of seven concurrent GETs for a combined 116 requests. Reads returned 36,576 bytes per boot. Public track and plans, 351-byte media range, both verified profiles, administrator plan access and 16 expected member denials across the two boots passed. The selected snapshot checks matched [WI009](WI-20261223-ATS-009-evidence-pack.md). The harness confirmed fixture and listener cleanup. No failed package checks or runtime attempts. Early file searches with unexpanded shell globs were corrected using explicit paths and rg filters.

### Chrome journeys

[Browser](../../scripts/validation/sales_storefront_browser.cjs#L45) launched headless Chrome with synthetic signup, explicit adult declaration and local verification. Requests outside the relay origin were blocked. [Journey](../../scripts/validation/sales_journey.py#L227) started a separate local MySQL fixture with loopback mail and billing responders per case. [Database checks](../../scripts/validation/sales_storefront_browser.py#L290) verified the resulting rows.

| Scenario | Time KST | Direct result |
| --- | --- | --- |
| monthly-withdrawal | 15:41:39–15:42:48 | PASS. Repeat request left one private ticket, one answer, three inquiry notices, unchanged purchase and review in progress. |
| annual-renew | 15:42:48–15:43:44 | PASS. Initial and renewal approvals, two pending notices, one license UUID covering two periods. |
| mobile | 15:43:44–15:44:35 | PASS. One monthly mock approval, subscription, queued success notice, one license, logout and same-tab switch to a non-subscriber. |
| monthly-resume | 15:44:35–15:45:36 | PASS. One mock approval, cancellation and reactivation, three queued notices and unchanged paid license. |
| annual-mobile | 15:45:36–15:46:32 | PASS. One annual mock approval, subscription, queued success notice, one license, logout and same-tab switch to a non-subscriber. |

All five cases printed the verified pricing JAR digest. Observed subscription 403 and foreign license 404. Mobile cases ran in a 390 × 844 touch context, stopping before the administrator UI. Desktop cases included administrator checks. The four-pin comparison passed again after Chrome.

## Scope checks and limits

- [x] Rebuilt and verified the named pricing pair. MA independently reproduced the same JAR digest with a temporary LF-normalized source tree. No separate checkout claim for the web output.
- [x] Checked selected journeys and mixed requests on loopback. No real identities, payments, mail delivery, scheduler, phone hardware, operating server, backup, commercial access or capacity results. Other combinations need separate evidence.
- [x] Preserved the old pair and recorded separate digests. Local build outputs may be overwritten by a later build. Recheck all pins before reuse.

## Rollback

To retire only this build change, restore the PC-only Gradle conditions. Keep WI015's HTTP checks. Use the matching WI135 archive with explicit archive mode for historical comparison. To reproduce the older release as default, restore the corresponding source revision, JAR, compiler tree, web output and old default digest together, then verify all four historical digests against WI135 before execution.
