# WI-20261220-ATS-088 · Price decision release

## Summary

Stage 18 adds one member decision POST to the isolated storefront and retains the service's existing renewal consent rules.

## Scope / DoD Check

- [x] Distinct release ID, package directory and route manifest
- [x] Active synthetic paid member only. No administration, payment, refund or renewal endpoint added
- [x] Focused consent and renewal tests with isolated H2 and a synthetic provider

## Reference Documents

[REQ-027](../user/REQ-20261220-ATS-027.md) and [handoff](WI-20261220-ATS-088-handoff.md) supplied Tier 0 core, development, documentation, glossary and frontend standards, Tier 1 quality, security, access and versioning rules, and Tier 2 decision and evaluation pointers for se. The integration owner records runtime checks separately.

## Evidence Pointers

- [Gradle](../../build.gradle), [IntegratedRoutes](../../src/salesRelease/java/com/atstudio/atstudio/config/IntegratedRoutes.java) and [pricing manifest](../../src/salesRelease/resources/pricing-routes.txt) isolate the 130-operation manifest. Compared with the original 129 entries the only difference is POST /api/user-subscriptions/me/price-changes/{changeId}/decision. SHA-256 aa006f00a000839bdaceb382d2b0a206fde55ac62b9ef2fdb718eacc906cde56.
- [SalesJourney](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesJourney.java) requires the paid synthetic buyer, an active matching agreement, immutable purchase proof, and a valid fixture. [RestrictedSales](../../src/salesRelease/java/com/atstudio/atstudio/config/RestrictedSales.java) enables [strict decision input](../../src/salesRelease/java/com/atstudio/atstudio/config/LocalDecisionBody.java) only for this release. The existing controller and [pricing service](../../src/main/java/com/atstudio/atstudio/service/PricingConsentService.java) check ownership and relevance under the agreement lock.
- [Route and input tests](../../src/salesReleaseTest/java/com/atstudio/atstudio/config/SalesJourneyTest.java), [renewal command tests](../../src/test/java/com/atstudio/atstudio/service/RecurringRenewalCommandIntegrationTest.java) and [annual evidence tests](../../src/salesCandidateTest/java/com/atstudio/atstudio/service/SalesOrderEvidenceIntegrationTest.java).

## Commands and outputs

Windows, 2026-12-20 KST, main 2076274 plus working files.

    $env:ATS_SALES_RELEASE_ID='ats-local-18-20261220'
    .\gradlew.bat --offline -PsalesRelease=true --max-workers=3 bootJar
    .\gradlew.bat --offline -PsalesRelease=true --max-workers=3 test --tests '*SalesJourneyTest' --tests '*IntegratedRoutesTest' --tests '*RestrictedSalesTest' --tests '*SalesReleaseTest' --tests '*IntegratedAttachmentPolicyTest' --tests '*SalesRecordingTest' --tests '*EmailServiceTest' --tests '*TossBillingProviderTest' --tests '*PaymentCommandTransactionFenceTest' --tests '*BillingAgreementApplicationServiceTest' --tests '*BillingAgreementCleanupProviderExecutorTest' --tests '*LicenseServiceTest' --tests '*PaymentRecoveryReadServiceTest' --tests '*DownloadServiceTest' --tests '*LicenseControllerTest' --tests '*RecurringRenewalCommandIntegrationTest'
    .\gradlew.bat --offline -PsalesCandidate=true --max-workers=3 test --tests '*SalesOrderEvidenceIntegrationTest'

## Tests

The release suite passed 164 tests across 16 classes. All 793 project classes matched the compiled release output. The JAR contained only pricing-routes.txt among route manifests. SHA-256 febec142df301eade3161231951ef592ec957f383d7a744f01b3f54aba40ce53.

The first candidate run passed 46 and failed four new assertions because BigDecimal equality distinguished 1050000 and 1050000.00. The test now compares numeric values and separately asserts revision, previous price, date, empty decision and eligibility. All four focused cases passed. The full candidate rerun passed 50 of 50 at 20:58 KST. The synthetic annual Premium fixture scheduled an increase from KRW 999,000 to 1,050,000 and evaluated a logical renewal claim two days ahead. Only acceptance produced an increased order. Silence, decline and withdrawal produced no renewal order and suspended the agreement. All original expiration dates were preserved. This claim check stops before provider submission. The separate recurring command suite also tests submission and withdrawal using a simulated provider.

## Risks / Rollback

No real scheduling, user mail, external provider, production data, backup, deployment or Git changes. Stop serving the local 18 bundle and return to matching prior local artifacts if needed. Keep the operational release on hold pending independent review.
