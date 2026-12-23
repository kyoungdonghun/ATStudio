# Evidence Pack · WI-20261220-ATS-071

## Summary

On 2026-12-20 KST, pg reviewed the ⑮ local synthetic buyer and operator flow on Windows main 2076274 with working changes. The application now enforces the same purchase restrictions as the storefront before it opens an order or submits a confirmation.

## Scope / DoD Check

- [x] Compare all 125 original integrated routes with the packaged JOURNEY manifest and check the four intentional additions.
- [x] Require a verified, enabled, complete individual buyer and the fixed local plan for the purchase and original-file routes.
- [x] Check member versus operator reads, consent, reference identity, single-charge handling, licensing and repeat delivery.
- [x] Reproduce the stale decline-cleanup mock, exercise real result conversion with a synthetic provider and test uncertain deletion.
- [x] Keep HOLD, the 13r release and the operating B2 download policy separate.

## Reference Documents (Tier 0-2)

[Handoff](WI-20261220-ATS-071-handoff.md) under [REQ-022](../user/REQ-20261220-ATS-022.md). Rule source `.claude/config/context-injection-rules.json`, pg security review, required tiers [0, 1]. Tier 0 includes core principles, documentation, development, glossary and frontend standards. Tier 1 includes quality gates, security, access control and versioning. Tier 2 includes the index, evaluation template and React guidance. Prior [application](WI-20261220-ATS-062-evidence-pack.md) and [browser](WI-20261220-ATS-069-evidence-pack.md) evidence describes the earlier JAR.

## Evidence Pointers

- [SalesJourney](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesJourney.java) lines 80–109 and 145–166. The old application restricted the account and fixture but would accept preparations outside the screen's monthly individual Standard plan. It could forward an unexpected authentication value to the mock. Verify the plan row, active flag, list price, quota and absence of price changes. Reject a different plan, billing cycle or purpose before preparation. Require the fixture authorization, quote and exact KRW 9,900 confirmation amount. [RestrictedSales](../../src/salesRelease/java/com/atstudio/atstudio/config/RestrictedSales.java) lines 57–62 installs the advisor only in JOURNEY.
- [SalesJourneyTest](../../src/salesReleaseTest/java/com/atstudio/atstudio/config/SalesJourneyTest.java) lines 132 onward. The Spring advisor blocks seven invalid command variants before invoking the mock service and accepts both valid calls. Admin, deleted, incomplete and unrelated principals each fail the four restricted paths before data access.
- [PaymentCommandTransactionService](../../src/main/java/com/atstudio/atstudio/service/PaymentCommandTransactionService.java) checks command ownership and the customer reference and locks the agreement before claiming an attempt. [SalesOrderEvidence](../../src/salesCandidate/java/com/atstudio/atstudio/service/SalesOrderEvidence.java) requires an exact quote, the five confirmations, renewal consent and the accepted order's owner. The normal service checks remain in force. [Recovery reads](../../src/main/java/com/atstudio/atstudio/service/PaymentRecoveryReadService.java) and [license reads](../../src/main/java/com/atstudio/atstudio/service/LicenseService.java) use the member ID. [Security rules](../../src/main/java/com/atstudio/atstudio/config/SecurityConfig.java) restrict operator reads to administrators. [DownloadService](../../src/main/java/com/atstudio/atstudio/service/DownloadService.java) and [sales license evidence](../../src/salesCandidate/java/com/atstudio/atstudio/service/SalesLicenseEvidence.java) require eligible paid rights for both initial and repeat downloads and bind the recording hash to the license and order.
- [Order integration tests](../../src/salesCandidateTest/java/com/atstudio/atstudio/service/SalesOrderEvidenceIntegrationTest.java) lines 323–380. The common fixture mocked the cleanup executor without returning a result. Route that call to the actual cleanup logic with a synthetic provider and synthetic key. Verify that a declined order blocks the sibling attempt and new preparation while deletion runs. After confirmed cleanup the agreement remained cancelled. Retrying the sibling failed, then a fresh order and fresh consent succeeded. An uncertain deletion retains the key reference and one incident, blocks new preparation and repeated submission, and creates zero payments, subscriptions or success notices.

## Commands & Outputs

    $env:ATS_SALES_RELEASE_ID='ats-local-14r-20261220'
    .\gradlew.bat --offline -PsalesRelease=true --max-workers=3 test --tests '*SalesJourneyTest'
    .\gradlew.bat --offline -PsalesRelease=true --max-workers=3 bootJar
    .\gradlew.bat --offline -PsalesRelease=true --max-workers=3 test --tests '*SalesJourneyTest' --tests '*IntegratedRoutesTest' --tests '*RestrictedSalesTest' --tests '*SalesReleaseTest' --tests '*IntegratedAttachmentPolicyTest' --tests '*SalesRecordingTest' --tests '*EmailServiceTest' --tests '*TossBillingProviderTest' --tests '*PaymentCommandTransactionFenceTest' --tests '*BillingAgreementApplicationServiceTest' --tests '*BillingAgreementCleanupProviderExecutorTest' --tests '*LicenseServiceTest' --tests '*PaymentRecoveryReadServiceTest' --tests '*DownloadServiceTest' --tests '*LicenseControllerTest'
    Get-ChildItem build/sales-journey-java/libs/*jar | Get-FileHash

Separate shell for the candidate tests

    .\gradlew.bat --offline -PsalesCandidate=true --max-workers=3 test --tests '*SalesOrderEvidenceIntegrationTest.definitiveFailureAllowsNewOrderOnlyAfterCleanup' --tests '*SalesOrderEvidenceIntegrationTest.unknownCleanupBlocksAnotherOrderAndKeepsReconciliationEvidence'
    .\gradlew.bat --offline -PsalesCandidate=true --max-workers=3 test --tests '*SalesChargeVerificationTest' --tests '*SalesLicenseEvidenceTest' --tests '*SalesOrderEvidenceIntegrationTest'

JAR SHA-256 `45eebb13f2c52b57d047519a399f853be5e7d6e3546f546758e04924fcde8f02`. Python zipfile and hashlib over BOOT-INF/classes/journey-routes.txt with LF normalization matched the source and pin `9cb5442ea21a3b36922def00b55d34c6a488a85e4453f15f85f3bff70d087b8f`. Comparing the lines against integrated-routes.txt found 125 retained, zero removed and four added operations for signup, verification, confirmation and original delivery.

## Tests

- The release XML under build/sales-journey-java/test-results/test counted 140 passed in 15 suites, including the 8 journey checks and all 4 existing cleanup executor checks. Zero failures, errors or skips.
- Candidate run history under build/test-results/test. The first three-suite run passed 120 of 121 checks. The decline case hit a null test double at completeDeclinedKeyCleanup. The first focused pair then passed the uncertain cleanup check and failed the successful retry because the fixture had timestamped the approval before the new consent. Generate the success at charge time using the local provider's existing probe. The focused pair then passed. The final three suites passed all 122 checks with zero failures, errors or skips, covering 42 charge verification, 35 license and 45 order cases. Counts exclude repeated focused checks.
- [WI-072](WI-20261220-ATS-072-evidence-pack.md) owns the browser and relay evidence. Its separate local run observed 403 for disallowed product, cycle, purpose, amount, authorization or missing quote and 400 for incomplete consent, with no new order, attempted charge or upstream call in those negative probes.

## Risks / Rollback

The JAR ID remains 14r to match the local harness. Its rebuilt SHA-256 identifies the exact bytes. The 129 route entries establish inventory only. Business tests use in-memory H2 and synthetic providers. Real card or mail delivery, all UI actions, nginx, external recovery, deployment and production data remain outside scope. Stop the opt-in rehearsal or start the release in HOLD without the journey argument. No production, backup schedule or Git write occurred.
