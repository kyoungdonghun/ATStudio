# Evidence Pack WI-20261220-ATS-139

## Summary and scope

Independent cr review on the Windows work PC, 2026-12-20 KST. Branch main, HEAD 207627434fa350a8908f9d4eb02d1115a9ce9496 plus concurrent working changes. Original ⑮. Corrected overlapping checkout preparation, same-day enforcement and incomplete reconciliation before disposal. The reviewed local build passed with synthetic inputs. External acceptance and original ⑱ remain on HOLD.

- [x] Trace the sole designated verified adult, individual STANDARD monthly KRW 9,900 order, one provider attempt and one verification plus one success notice.
- [x] Reproduce failures, verify corrections and distinguish standalone startup from simulated integration.
- [x] Reconcile the final archive, served frontend, helpers and SQL. Retain ambiguous claims and limit cleanup to the newly created trial database.

## Reference documents

[REQ-031](../user/REQ-20261220-ATS-031.md), [handoff](WI-20261220-ATS-139-handoff.md) and [user summary](../user/WI-20261220-ATS-139-summary.md). MA injection per .claude/config/context-injection-rules.json, cr review [0, 1]. Tier 0 docs/standards/{core-principles,documentation-standards,development-standards,glossary,frontend-standards}.md. Tier 1 docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md. Tier 2 docs/index.md, docs/templates/eval-report-template.md and .agents/skills/react-best-practices/AGENTS.md. Review context includes WI130–134, WI136–138, WI140–144 and the WI135 build coordination. Used test, React best practices and create-wi-evidence-pack skills.

## Findings, corrections and evidence

1. [Race regression](../../src/salesReleaseTest/java/com/atstudio/atstudio/service/SalesTestConfirmationTest.java#L215) paused the first real prepare after its empty-ledger check. A distinct key created a second order before the first resumed. Baseline build/wi139/before.xml and before.log show two IDs in H2. The existing final guard refused a multiple-order ledger. This failure did not demonstrate two charges. [PC advisor](../../src/salesRelease/java/com/atstudio/atstudio/service/SalesTestConfirmation.java#L100) now admits one preparation through the separate transactions at a time and releases in finally. It rechecks the durable command key. A single app is enforced by [the file reservation](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesPcAccess.java#L75). The winner can retrieve the same order, accept, confirm and finish once. Another key and repeated confirmation are refused. Existing [locked claim](../../src/main/java/com/atstudio/atstudio/service/PaymentCommandTransactionService.java#L209) and the committed first-attempt checks remain authoritative across requests.
2. The operator already bound mail to a KST usage date. Added the same check to [PC configuration](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesPcTest.java#L95), [ingress](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesPcAccess.java#L131) and [merchant checks](../../src/salesRelease/java/com/atstudio/atstudio/service/SalesTestConfirmation.java#L262), including between issue and charge. [Synthetic startup](../../scripts/validation/sales_pc/rehearse.py#L168) supplies today's date. Updated SalesPcAccessTest, SalesPcOrdersTest and SalesTestConfirmationTest. [Relay](../../scripts/validation/sales_pc/pc_mail.py#L240) also checks after the human prompt, before sender input and before listening. test_pc_mail.py exercises a simulated midnight during confirmation without reading private routing. [Retained fixture](../../scripts/validation/sales_pc/pc_database.py#L184) now uses disabled seed logins, removing the unused PATH Java and dynamic Gradle cache dependency. test_pc_database.py verifies both seeded accounts.
3. [Seven independent MySQL contradictions](../../scripts/validation/sales_pc/test_pc_review.py#L59) changed the successful synthetic transaction one fact at a time. Initially six escaped the comparison. These were a cancelled subscription, changed case in the quote order ID, payment transaction ID, mail event or signup policy version, and pending key cleanup. The altered paid amount was already rejected. See build/wi139/before-ledger.log. The positive checkout marker there covers only the browser journey. The reconciliation assertions failed. [Comparison](../../scripts/validation/sales_pc/rehearse.py#L62) now checks the DB release and UUID, exact policy and transaction values, subscription owner and period, agreement, no incident or retry, matching approval payload and mail fingerprint. All seven contradictions stopped comparison and restored synthetic data passed. No DML was added to the operator comparison.
4. [PC member guard](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesPcAccess.java#L156), [order registration](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesPcOrders.java#L20) and [receipt proof](../../src/salesRelease/java/com/atstudio/atstudio/service/mail/SalesTestReceipt.java#L65) limit the registered and verified buyer, charge and synchronous notice. [React checkout](../../frontend/src/pages/subscriber/SubscriptionPaymentPage.tsx#L777), [return processing](../../frontend/src/pages/subscriber/SubscriptionPaymentPage.tsx#L497) and [edge](../../scripts/validation/sales_pc/edge.py#L155) require the pinned origin, session, order, quote and callback. Browser testing used the same served build with a synthetic SDK and local provider. No approval POST followed replay. No original download, license or refund.
5. [Operator](../../scripts/validation/sales_pc/pc_operator.py#L285) requires an isolated interactive console, reviewed inputs, unused reservation, human consent, age and usage confirmation, independent recipient, service and merchant pins and private key entry. [Instructions](../../scripts/validation/sales_pc/pc_operator.py#L224) bound browser access to 30 minutes or KST midnight. [Mail claims](../../scripts/validation/sales_pc/pc_mail.py#L105) precede submission. [Cleanup](../../scripts/validation/sales_pc/pc_operator.py#L254) requires matching receipt, both pairs of mail markers, user acknowledgement, [clean shutdown and unchanged inventory](../../scripts/validation/sales_pc/pc_database.py#L223). Only the trial DB is removed. The anonymous reservation remains consumed. Synthetic relay imports used an empty temporary LOCALAPPDATA. No operator run or private status check.

## Reproduction and results

PowerShell from repository root in separate child sessions. Reserve the three PC ports exclusively during the opt-in tests. Use only the already built local assets. All scratch logs below are under build/wi139.

~~~powershell
$env:ATS_SALES_RELEASE_ID='ats-pc-15-20261220'
.\gradlew.bat --offline --no-daemon --max-workers=2 --project-cache-dir build/wi139/project-cache -PsalesRelease=true --console=plain prepareSalesRelease test --tests '*SalesTestConfirmationTest.overlappingPrepareKeepsOneUsableOrder' --tests '*SalesTestConfirmationTest.failureConsumesTheOrderAndNeverCleansUpExternally' --tests '*SalesPcAccessTest.expiredCheckCannotStartOrServe' --tests '*SalesPcAccessTest.isolatedSettings'
.\gradlew.bat --offline --no-daemon --max-workers=2 --project-cache-dir build/wi139/project-cache -PsalesRelease=true --console=plain test --tests '*SalesTestConfirmationTest' --tests '*SalesPcAccessTest' --tests '*SalesPcOrdersTest' --tests '*SalesTestReceiptIntegrationTest' --tests '*SalesReleaseTest' --tests '*RestrictedSalesTest' --tests '*SalesJourneyTest'
~~~

Focus 9/9, then 117/117 across seven suites in order 25, 26, 2, 18, 10, 16, 20, zero skipped. See focus.log, suite.log and preserved/test-results/test. The focused tests overlap the suite. Initial compilation noted existing deprecation and unchecked uses.

~~~powershell
Push-Location frontend
.\node_modules\.bin\vitest.cmd run --maxWorkers=2 src/salesRelease/pcTest.test.tsx src/salesRelease/restrictedTestConfirmation.test.ts src/pages/subscriber/SubscriptionPaymentPage.test.tsx src/pages/auth/SignupPage.test.tsx src/pages/auth/EmailVerifyPage.test.tsx src/pages/auth/LoginPage.test.tsx src/api/client.test.ts src/api/auth.test.ts vite.config.test.ts src/salesRelease/pricingMember.test.tsx
Pop-Location
python -B -m unittest -v scripts.validation.sales_pc.test_edge scripts.validation.sales_pc.test_pc_mail scripts.validation.sales_pc.test_pc_database scripts.validation.sales_pc.test_pc_operator.OperatorTest
$env:ATS_PC15_LOCAL_SYNTHETIC='1'
$env:PLAYWRIGHT_MODULE=Join-Path $env:LOCALAPPDATA 'npm-cache/_npx/e41f203b7505f1fb/node_modules/playwright-core'
python -B -m unittest -v scripts.validation.sales_pc.test_pc_review.PcReviewTest.test_standalone_pc_jar_readiness_only
python -B -m unittest -v scripts.validation.sales_pc.test_pc_review.PcReviewTest.test_conflicting_ledger_stays_on_hold
python -B -m unittest -v scripts.validation.sales_pc.test_pc_operator.RetainedTrialTest
python -I -B scripts/validation/sales_pc/pc_operator.py --fingerprint
~~~

- frontend.log 390/390 in ten files. checks.log 26/26 Python edge, SMTP, retained DB and operator checks. Three additional Python tests passed individually.
- jar-start.log 34.046 s. [Standalone JAR](../../scripts/validation/sales_pc/test_pc_review.py#L26) started through the actual java -jar entry with synthetic values and no SMTP listener. Only the loopback capabilities GET. Two unchanged seed accounts, zero verification tokens, orders, agreements and notices. Second archive reservation refused. Closed unmatched synthetic state remained until test teardown.
- ledger.log 57.588 s. Synthetic Chrome, real MySQL and offline provider. Seven subcases rejected after correction. retained.log 50.942 s. A separate fresh synthetic run through WI143 and WI144 completed comparison, scoped cleanup and blocked reuse. Each browser fixture saw one issue, one charge and two distinct local captures. Port ownership and shutdown checked. The standalone startup did not execute checkout.

## Release identity

The PC JAR at build/sales-pc-java/libs/ATStudio-0.0.1-SNAPSHOT-sales-release.jar is SHA-256 **b35f382bb6c80d701e4d940a58000717f529a48ce1a533fae5f401437ddcbdaa**. Independently compared all 803 class bytes to the preserved PC build, current PC classes and the rebuilt pricing classes. Five SQL inputs matched the archive. Start-Class, dedicated release, TEST HOLD and excluded test launcher were verified. The ordinary pricing and PC archives retain distinct identities.

Reconstructed the file list independently of the operator. It contains the JAR, six PC scripts, two migration scripts, five SQL files, relay, two submitters and five served frontend inputs including the release marker. Hash each file with SHA-256, sort by repo-relative slash path, encode the compact JSON map in ASCII and hash it. Local build/wi139/manifest.json and the fingerprint command both yielded **5f2a319806a68e6a48379bd5a12acf18d968ab49ecc29247d90d9ab4da01c57d**. Stored exactly 64 ASCII bytes in [reviewed.sha256](../../scripts/validation/sales_pc/reviewed.sha256). This supersedes the earlier WI143 digest. A changed input requires a new review.

## Limits, rollback and follow-up

No private contacts, real keys, provider calls, external SDK, actual inbox, customer data, B2 runtime, production, Git writes or ⑱ activation. The digest covers local inputs and assumes a trusted PC and installed tools. The existing mail allowance gate is December 2026 only. The operator must verify the same-day allowance, zero additional cost, designated consenting adult, exact TEST merchant, two delivered messages and closed guest browser. No provider-side cleanup, bill-key retrieval, refund or retry is authorized by this review. Retained ambiguous state needs a separate read-only comparison before disposal. This runner cannot reopen a consumed attempt. The transient Java encryption key is not recoverable from the retained ledger alone.

To withdraw, remove the review receipt first and withhold the dedicated archive, then reverse only the above WI139 changes. Preserve all consumed or ambiguous records. WI121 should separate the local review from outstanding operator and provider acceptance.
