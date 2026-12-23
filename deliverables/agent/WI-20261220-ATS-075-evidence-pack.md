# Evidence Pack · WI-20261220-ATS-075

## Summary

On 2026-12-20 KST, se built the local annual journey JAR on Windows, main 2076274 plus working files. [Request](../user/REQ-20261220-ATS-023.md) · [Summary](../user/WI-20261220-ATS-075-summary.md)

## Scope / DoD Check

- [x] Add annual Standard for the synthetic individual buyer alongside monthly. Retain the monthly-only 14r identity and separate outputs.
- [x] Preserve the application route contract, owner verification, quote binding, local-only endpoints and default HOLD.
- [x] Build and run focused Java regression tests. WI-076 owns browser and mock provider checks.

## Reference Documents

[Handoff](WI-20261220-ATS-075-handoff.md) provides Tier 0 core, documentation, development, glossary and frontend standards, Tier 1 quality, security, access and versioning policies, Tier 2 index, evaluation template and React guidance. See [previous review](WI-20261220-ATS-073-evidence-pack.md).

## Evidence Pointers

- [Build](../../build.gradle#L201) selects a separate output path for ats-local-16-20261220. [IntegratedRoutes](../../src/salesRelease/java/com/atstudio/atstudio/config/IntegratedRoutes.java) checks the identity header, route manifest and pinned hash. [RestrictedSales](../../src/salesRelease/java/com/atstudio/atstudio/config/RestrictedSales.java) passes the packaged identity to the advisor and admission rules.
- [SalesJourney](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesJourney.java#L86) allows the new fixture to prepare MONTHLY and YEARLY for plan 1 only. The active plan must match both [seed](../../src/main/resources/seed.sql#L17) prices and quota. The advisor permits only the two exact amounts. The existing [transaction](../../src/main/java/com/atstudio/atstudio/service/PaymentCommandTransactionService.java#L221) validates owner, customer and exact stored amount before claiming. [Evidence](../../src/salesCandidate/java/com/atstudio/atstudio/service/SalesOrderEvidence.java#L75) verifies order-specific quote and consent.
- [Tests](../../src/salesReleaseTest/java/com/atstudio/atstudio/config/SalesJourneyTest.java) exercise release separation, wrong plan, fractional price, monthly equivalent, un-discounted total, zero, and valid yearly requests through the proxy. Actual transaction binding belongs to integrated checks.

## Commands & Outputs

    $env:ATS_SALES_RELEASE_ID='ats-local-16-20261220'
    .\gradlew.bat --offline -PsalesRelease=true --max-workers=3 bootJar
    .\gradlew.bat --offline -PsalesRelease=true --max-workers=3 test --tests '*SalesJourneyTest' --tests '*IntegratedRoutesTest' --tests '*RestrictedSalesTest' --tests '*SalesReleaseTest' --tests '*IntegratedAttachmentPolicyTest' --tests '*SalesRecordingTest' --tests '*EmailServiceTest' --tests '*TossBillingProviderTest' --tests '*PaymentCommandTransactionFenceTest' --tests '*BillingAgreementApplicationServiceTest' --tests '*BillingAgreementCleanupProviderExecutorTest' --tests '*LicenseServiceTest' --tests '*PaymentRecoveryReadServiceTest' --tests '*DownloadServiceTest' --tests '*LicenseControllerTest'

Initial patch preparation stopped before writing due to the shell's default decoding. Retried with UTF-8. Gradle both succeeded. The compiler reported deprecation and unchecked-use notes. XML under build/sales-journey16-java/test-results/test showed 15 classes, 142 tests, zero failures, errors or skips. Python zipfile compared the compiled SalesJourney, IntegratedRoutes and RestrictedSales classes including nested classes against the archive. All matched. The 129 journey entries retained all 125 integrated routes.

| Artifact | SHA-256 |
|---|---|
| build/sales-journey16-java/libs release JAR | cb1f8d3fc5ddda4150c7add510969a20f7b7b96dffdd03af5482f29314c0a8cd |
| Preserved build/sales-journey-java/libs 14r JAR | 45eebb13f2c52b57d047519a399f853be5e7d6e3546f546758e04924fcde8f02 |

## Risks / Rollback

Only local synthetic Java coverage. The previous paired JAR and web remain available for monthly replay. Stop the isolated annual fixture to withdraw it. No operating service, B2 policy, backup schedule, remote payment, mail delivery, recurring charge, refund or Git history change.
