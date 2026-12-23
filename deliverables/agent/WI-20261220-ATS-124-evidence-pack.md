# Evidence Pack WI-20261220-ATS-124

## Scope and references

QA integration, 2026-12-20 KST on local Windows main 207627434fa350a8908f9d4eb02d1115a9ce9496 with existing working changes. [REQ-031](../user/REQ-20261220-ATS-031.md), [handoff](WI-20261220-ATS-124-handoff.md), [summary](../user/WI-20261220-ATS-124-summary.md). Original steps 15 and 16. WI121 owns synthesis. Step 18 remains on hold.

MA injection per .claude/config/context-injection-rules.json for qa-integ. Tier 0 docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md. Tier 1 docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md. Tier 2 docs/index.md, docs/templates/eval-report-template.md and .agents/skills/react-best-practices/AGENTS.md. Prior runs WI108, WI112, [WI117](WI-20261220-ATS-117-evidence-pack.md), [WI120](WI-20261220-ATS-120-evidence-pack.md). Inputs [WI125](WI-20261220-ATS-125-evidence-pack.md), [WI126](WI-20261220-ATS-126-evidence-pack.md), [WI127](WI-20261220-ATS-127-evidence-pack.md).

## Patch and reproduction

[Restart check](../../scripts/validation/sales_read_restart.py#L17) SHA-256 230239c1af64591c7c7fdef61b5199c424fe02549e19dfd03bd77e7f364697cd. Only the supplied WI125 digest is accepted. The old WI120 digest is retained in a comment. Use existing local release and reference classes, web output, JDK, MySQL, FFmpeg, Chrome and Playwright with exclusive loopback ports 18083 and 18084. No builds. From project root in PowerShell run the four-pin check before and after the tests.

~~~powershell
$env:ATS_STOREFRONT_PRICING='18'
$env:ATS_SALES_RELEASE_ID='ats-local-18-20261220'
python -B scripts/validation/sales_pair_check.py --jar-sha256 5c1cc4a705970e4fa0a3c789568170f281d9c871958cfeddb4768023eb026d01 --web-sha256 1de03d3d895be90d48bcbe4e2ac62aafd1cf1412ffaab43725f5a0b56092b8df --sql-sha256 a3e48d573c644e85534ac56cab55f37a1828de65f5a18f6e01a1b98c2fb49c11 --manifest-sha256 c7c4e08b1550de854ae2626cd8b886252971ea6be6f68468098c1c45ef0e7f3e
$env:PLAYWRIGHT_MODULE=Join-Path $env:LOCALAPPDATA 'npm-cache/_npx/e41f203b7505f1fb/node_modules/playwright-core'
python -B -m unittest discover -s scripts/validation -p test_sales_read_restart.py
if ($LASTEXITCODE) {exit 1}
python -B -u scripts/validation/sales_read_restart.py
if ($LASTEXITCODE) {exit 1}
python -B -u scripts/validation/sales_control_restore.py
if ($LASTEXITCODE) {exit 1}
python -B -u scripts/validation/sales_storefront_browser.py monthly-resume annual-resume monthly-renew annual-renew
~~~

## Direct observations

- [Pair checker](../../scripts/validation/sales_pair_check.py) matched 794 classes and 155 served files. Of 171 routes, 132 allowed including cancellation and reactivation, 39 held. Release ats-local-18-20261220.
- [Restart tests](../../scripts/validation/test_sales_read_restart.py) passed 4/4. Two boots on one migrated fixture, three simultaneous workers each reading eight times per boot. [Checks](../../scripts/validation/sales_read_restart.py#L145) passed for list, media range and profile with fresh login per boot. Stable database and selected user fields, receipt and audio digests. 48 reads and two logins, 17,270 response body bytes, 33.694 s excluding fixture setup and disposal. PASS CLEAN.

| Boot | Listener s | Read bytes | Read p50 / p95 / max ms | Login bytes | Login ms |
|---|---|---|---|---|---|
| 1 | 15.703 | 8136 | 25.72 / 71.18 / 89.68 | 499 | 530.70 |
| 2 | 15.344 | 8136 | 21.32 / 74.31 / 85.48 | 499 | 523.57 |

- [Control restore](../../scripts/validation/sales_control_restore.py#L44) independently restored 62 business tables and one control table in the same disposable instance. Compared definitions, data, generators including payment order high water 7111 and four files. Rejected eight damage cases, incomplete launch records, incorrect release and server UUID. CLEAN. This drill uses the release ID without launching the JAR.
- [Browser regression](../../scripts/validation/sales_storefront_browser.py#L510) ran four isolated Chrome scenarios in the order shown. Each printed the same JAR digest. Monthly and annual cancellation then reactivation each retained one mock charge, payment and cancellation notices and the existing paid license. Monthly and annual renewal each produced two mock approvals including the original purchase, two pending notices, one UUID and two periods. Subscription 403 and foreign license 404 observed in all four scenarios. Exit 0. Final four-pin comparison unchanged. No listeners on 18083 or 18084 after exit.

## Limits and rollback

The pair predates WI128. MA reported an overlapping administrator closure and answer race under separate investigation. These serial subscription scenarios do not test inquiry concurrency or later source revisions. Compare each replacement build independently before using these results. No continuous sessions, graceful shutdown guarantee, crash recovery, external payment, mail delivery, scheduled renewal, live restore, capacity or deployment claims. Keep WI120 evidence intact. To roll back, restore the prior WI120 literal only alongside its matching snapshot. Do not adopt new digests automatically.
