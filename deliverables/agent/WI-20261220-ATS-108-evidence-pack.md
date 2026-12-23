# Evidence Pack · WI-20261220-ATS-108

## Summary

Independent local review of WI-105 through WI-107 reproduced and corrected two errors before running the pricing release regression on 2026-12-20 KST. The original roadmap stays at local verification. Stage 18 remains on hold.

## Scope / DoD Check

- [x] Verify the one-shot trigger, both proofs, expiry, renewal and held controls against the working tree.
- [x] Keep the earlier failure results and identify the exact JVM and web assets under test.
- [x] Separate browser evidence, component tests, static checks and out-of-scope effects.

## Reference Documents (Tier 0–2)

[REQ-031](../user/REQ-20261220-ATS-031.md), [handoff](WI-20261220-ATS-108-handoff.md), [summary](../user/WI-20261220-ATS-108-summary.md). Context from the MA under .claude/config/context-injection-rules.json, cr, independent review.

| Tier | References |
| --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md |
| 1 | docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md |
| 2 | docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md |

## Evidence Pointers

Windows local main 207627434fa350a8908f9d4eb02d1115a9ce9496 plus working files, cr. [Prior regression](WI-20261220-ATS-100-evidence-pack.md), [inventory](WI-20261220-ATS-101-evidence-pack.md), [release](WI-20261220-ATS-105-evidence-pack.md), [fixture](WI-20261220-ATS-106-evidence-pack.md), [controls](WI-20261220-ATS-107-evidence-pack.md).

- [RestrictedSales.signal](../../src/salesRelease/java/com/atstudio/atstudio/config/RestrictedSales.java#L90) accepted any suffix following the fixed line. The launcher now reads at most one extra byte to require EOF. [The fixture](../../scripts/validation/sales_journey.py#L251) closes its pipe after one frame. The first line previously satisfied the signal check even if followed by another command. That input is now rejected. No route or scheduler added.
- [SalesJourney.matchesApproval](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesJourney.java#L248) accepted future local settlement timestamps. Both payments now require approval at or before confirmation and confirmation at or before the current Seoul time. [Period binding](../../src/salesCandidate/java/com/atstudio/atstudio/service/SalesOrderEvidence.java#L237) stores DATETIME(6). Approval parses an offset and compares in Seoul. [Regression test](../../src/salesReleaseTest/java/com/atstudio/atstudio/config/SalesJourneyTest.java#L85) covers suffixes, initial and renewal future confirmations and equality. Existing H2 cases cover mismatched keys, amounts, times, incorrect terms, second-attempt approval and expired grants.
- [Calendar and SQL checks](../../scripts/validation/sales_storefront_browser.py#L178) age the completed synthetic purchase. [Browser](../../scripts/validation/sales_storefront_browser.cjs#L329) tests withdrawal after expiry and [renewed delivery](../../scripts/validation/sales_storefront_browser.cjs#L542). These do not simulate a failed provider charge in the withdrawal scenario.
- Compared the 171 method and route pairs in WI-101 with [pricing-routes.txt](../../src/salesRelease/resources/pricing-routes.txt). The 130 permitted pairs match exactly. All 41 H pairs are absent. Checked [Vite mapping](../../frontend/vite.config.ts#L192), WI-107 source controls and one distinctive hold message in each of the nine compiled screens. Browser checks include the operator lookup. Full interaction coverage across 41 rows was not attempted. Member channel edits retain their existing automatic requeue behavior.

## Commands & Outputs

~~~powershell
$env:ATS_SALES_RELEASE_ID='ats-local-18-20261220'
.\gradlew.bat --offline -PsalesRelease=true --max-workers=3 test --tests '*SalesJourneyTest' --console=plain bootJar
.\gradlew.bat --offline -PsalesRelease=true --max-workers=3 test --tests '*SalesJourneyTest' --tests '*IntegratedRoutesTest' --tests '*RestrictedSalesTest' --tests '*SalesReleaseTest' --tests '*IntegratedAttachmentPolicyTest' --tests '*SalesRecordingTest' --tests '*EmailServiceTest' --tests '*TossBillingProviderTest' --tests '*PaymentCommandTransactionFenceTest' --tests '*BillingAgreementApplicationServiceTest' --tests '*BillingAgreementCleanupProviderExecutorTest' --tests '*LicenseServiceTest' --tests '*PaymentRecoveryReadServiceTest' --tests '*DownloadServiceTest' --tests '*LicenseControllerTest' --tests '*RecurringRenewalCommandIntegrationTest' --console=plain
Push-Location frontend
.\node_modules\.bin\vitest.cmd run src/pages/admin src/pages/subscriber/WhitelistChannelPage.test.tsx src/test/salesQuoteJourney.integration.test.tsx --maxWorkers=2
Pop-Location
$env:PLAYWRIGHT_MODULE=Join-Path $env:LOCALAPPDATA 'npm-cache/_npx/e41f203b7505f1fb/node_modules/playwright-core'
$env:ATS_STOREFRONT_PRICING='18'
python -B -m unittest discover -s scripts/validation -p test_sales_storefront_relay.py
python -B scripts/validation/sales_storefront_browser.py monthly-renew annual-renew monthly-retry annual-retry
~~~

- JAR build/sales-journey18-java/libs/ATStudio-0.0.1-SNAPSHOT-sales-release.jar SHA-256 915a56c1a118b5f9b3ed1f2cdf3e1a95980093d80b70e259cdf0da785a1f93c4 including WI-110. Python zipfile compared 794/794 class paths and bytes under BOOT-INF/classes against classes/java/main. Embedded ID ats-local-18-20261220 names the synthetic pricing build.
- WI-106 storefront, 153 served files. URL-sorted [WI-095 method](WI-20261220-ATS-095-evidence-pack.md) SHA-256 c67254f4cdbd2f4d2bd8db2e5d1ae72b34e8a04252c6c2f3a18a44d9ff5fc27b.
- Both Chrome invocations imported WI-109 scripts/sales_migration/project.py SHA-256 c65c6e50ed086056f014d26610d38c85fa9e34f0a5bb38cba21ed53aa19fd153. WI-113 subsequently changed source-payment checks. A separate fresh Python process imported sales_journey, assigned r.p.RELEASE=RELEASE18 and called r.fixture() with SHA-256 098072f03065220ada7a955b1f0af415352fab162e3dece354e87394abf8599e. It verified one track, two synthetic users, no orders or payments and a matching launch row and server UUID. This separate check did not re-run Chrome.

## Tests

| Check | Result |
| --- | --- |
| Initial JAR 7c41b43f… with WI-109 | Both monthly-retry and annual-retry passed |
| New JUnit assertions before repair | Both selected tests failed at lines 94 and 211, expected false but received true |
| Corrected release JUnit | 19/19 SalesJourneyTest included in 165/165 across 16 TEST-*.xml suite roots under build/sales-journey18-java/test-results/test. No failures, errors or skips. Gradle reported unchecked test operations |
| Pricing relay | 32/32 passed |
| UI Vitest | 389/389 across 21 files, overlapping WI-107. jsdom emitted an unsupported navigation warning |
| Corrected release Chrome and disposable MySQL | 4/4 passed, process exit 0, no remaining listener at 18083 or 18084 at 22:46:24 KST |

Both successful renewals had two distinct mock approvals (initial plus renewal), two pending payment notices, one UUID, one download counted, four remaining, two dated license periods after redelivery, correct previous-period replacement label and another user's direct lookup denied with 404. The wave digest matched after renewal. Monthly and annual amounts were KRW 9,900 and KRW 99,000 per period.

Both expiry cases had a single mock purchase, no paid download or license and no second charge. The expired subscription and download returned 403. The previously accepted offer could be withdrawn once. Subsequent ACCEPT and DECLINE requests returned 400. SQL verified ACCEPT then WITHDRAW, two pending choice records in the mail queue and one initial payment notice.

## Risks / Rollback

The synthetic purchase timeline, price change date and retry status were advanced directly in the isolated database. Historical notice text remains a pre-shift snapshot. Renewal success called the service with a local billing double. The tests did not check external mail, real payment, automatic scheduling, delayed HTTP approval, changed-price renewal, multiple renewals, production, live backup or real data transfer. The one-shot input requires closing stdin. Calendar predecessor restrictions still apply.

To revert this WI, restore only the signal, time comparison and associated test hunks identified above, then regenerate the local release. Preserve unrelated changes and prior evidence. No persistent data changes.

## Follow-ups

WI-112 should recheck the final integrated versions. Separate WI-114 and WI-115 own the cancellation and reactivation scope. The 130/41 route split applies to this specific baseline.
