# Evidence Pack · WI-20261220-ATS-092

## Summary

Reviewed the stage 18 Java release and corrected stale decisions, eligibility checks, withdrawal during renewal retries and the final comparison of frozen order terms.

## Scope / DoD Check

- [x] Reproduced discrepancies with synthetic data and verified the revised decision, renewal and retry paths.
- [x] Retained the original 129 routes, the single stage 18 decision route, fixture restrictions and the operational hold.
- [x] Produced a local release JAR and checked class identity after running the separate candidate tests.

## Reference Documents

[REQ-028](../user/REQ-20261220-ATS-028.md), [handoff](WI-20261220-ATS-092-handoff.md) and [prior Java evidence](WI-20261220-ATS-088-evidence-pack.md). The cr review received Tier 0 core, development, documentation, glossary and frontend standards, Tier 1 quality, security, access and versioning policies, and Tier 2 decision, evaluation and React references via the handoff.

## Evidence Pointers

- [PricingConsentService](../../src/main/java/com/atstudio/atstudio/service/PricingConsentService.java) and [SubscriptionPricingController](../../src/main/java/com/atstudio/atstudio/controller/SubscriptionPricingController.java) check the latest decision row for the authenticated member and revision under the billing agreement lock. The version is zero with no prior decision. The strict version requirement and response field are enabled for the local stage 18 release. The prior contract remains unversioned by default.
- [LocalDecisionBody](../../src/salesRelease/java/com/atstudio/atstudio/config/LocalDecisionBody.java) accepts one member choice and one nonnegative, exact JavaScript integer. [SalesJourney](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesJourney.java) checks the buyer and purchase proof on the decision routes. During the three-day retry window only the original paid period can justify a withdrawal. Ordinary access and downloads still require current entitlement.
- [OrderEvidence](../../src/main/java/com/atstudio/atstudio/service/OrderEvidence.java), [SalesOrderEvidence](../../src/salesCandidate/java/com/atstudio/atstudio/service/SalesOrderEvidence.java) and [PaymentCommandTransactionService](../../src/main/java/com/atstudio/atstudio/service/PaymentCommandTransactionService.java) compare the frozen renewal record against the original due date immediately before authorizing a provider submission. Missing or inconsistent values cancel that pending renewal and suspend the agreement without submitting it.
- [SalesJourneyTest](../../src/salesReleaseTest/java/com/atstudio/atstudio/config/SalesJourneyTest.java) and [SalesOrderEvidenceIntegrationTest](../../src/salesCandidateTest/java/com/atstudio/atstudio/service/SalesOrderEvidenceIntegrationTest.java) cover strict input, paid evidence, stale requests, concurrency, withdrawn consent and distinct price revisions.

## Commands and outputs

Windows, 2026-12-20 KST. Local main 2076274 with working changes. The following Gradle tasks used the offline dependency cache.

    .\gradlew.bat --offline -PsalesCandidate=true --max-workers=3 test --tests '*SalesOrderEvidenceIntegrationTest.decisionRechecksAgreement*' --tests '*SalesOrderEvidenceIntegrationTest.changedPriceVersion*'
    $env:ATS_SALES_RELEASE_ID = 'ats-local-18-20261220'
    .\gradlew.bat --offline -PsalesRelease=true --max-workers=3 bootJar
    .\gradlew.bat --offline -PsalesRelease=true --max-workers=3 test --tests '*SalesJourneyTest' --tests '*IntegratedRoutesTest' --tests '*RestrictedSalesTest' --tests '*SalesReleaseTest' --tests '*IntegratedAttachmentPolicyTest' --tests '*SalesRecordingTest' --tests '*EmailServiceTest' --tests '*TossBillingProviderTest' --tests '*PaymentCommandTransactionFenceTest' --tests '*BillingAgreementApplicationServiceTest' --tests '*BillingAgreementCleanupProviderExecutorTest' --tests '*LicenseServiceTest' --tests '*PaymentRecoveryReadServiceTest' --tests '*DownloadServiceTest' --tests '*LicenseControllerTest' --tests '*RecurringRenewalCommandIntegrationTest'
    .\gradlew.bat --offline -PsalesCandidate=true --max-workers=3 test --tests '*SalesOrderEvidenceIntegrationTest'
    .\gradlew.bat --offline -PsalesRelease=true --max-workers=3 classes

## Tests

- Prior to correction all three reproduction cases failed. A suspended agreement and one with a moved renewal date each retained an offer. Changing only the saved price version after a renewal claim did not prevent submission authorization.
- Release tests passed 164/164 across 16 classes. Candidate H2 tests passed 56/56. Both XML report sets showed zero failures, errors and skips. Local paths are `build/sales-journey18-java/test-results/test` and `build/test-results/test`.
- Annual silence, decline and withdrawal created no renewal order. Acceptance produced the increased amount. The existing expiry remained intact. An earlier approved revision could not authorize a second price. Withdrawal during a retry prevented submission both before and after the retry claim. Two concurrent requests with one original version produced one successful decision. A stale acceptance after withdrawal added neither a decision nor a mail notice.
- Switching Gradle variants removed the release class directory during the initial file comparison. Recompiling the release classes and comparing all project class paths and bytes with Python zipfile produced 793 matches, zero differences. The release JAR at `build/sales-journey18-java/libs/ATStudio-0.0.1-SNAPSHOT-sales-release.jar` has SHA-256 `6ac93e02ce82f76b4d573a8a47bdc330cfdcda9a9c75aac0851b9eddbdca88ec`. The embedded pricing manifest has SHA-256 `aa006f00a000839bdaceb382d2b0a206fde55ac62b9ef2fdb718eacc906cde56`. Its only addition to the 129 journey routes is POST /api/user-subscriptions/me/price-changes/{changeId}/decision.

## Addendum · Final check of queued price requests

After the first release, the integration owner requested an additional check of notices already queued before a change of eligibility. [BillingMailOutbox.claim](../../src/main/java/com/atstudio/atstudio/service/mail/BillingMailOutbox.java) called [PricingConsentService.isCurrentRequest](../../src/main/java/com/atstudio/atstudio/service/PricingConsentService.java) with weaker criteria than the member's offer list. The latter now reuses the offer selection logic while retaining its checks for a current paid term, active agreement, open decision window, matching event details and absence of prior decisions. This does not permit new requests during an expired member's retry window.

    .\gradlew.bat --offline -PsalesCandidate=true --max-workers=3 test --tests '*SalesOrderEvidenceIntegrationTest.queuedPriceRequest*'
    .\gradlew.bat --offline -PsalesCandidate=true --max-workers=3 test --tests '*SalesOrderEvidenceIntegrationTest'
    $env:ATS_SALES_RELEASE_ID = 'ats-local-18-20261220'
    .\gradlew.bat --offline -PsalesRelease=true --max-workers=3 bootJar

The new test `queuedPriceRequestChecksCurrentOfferAtDispatch` queued a real outbox row in local H2, changed the fixture and called the transactional claim. The first run failed three of eight cases. A moved billing date, a future start date and a deactivated plan each incorrectly produced a delivery. The remaining cases were a normal offer, suspension, acceptance, decline and withdrawal. After correction the candidate suite passed 64/64 including all eight. Exactly one delivery could be claimed for the normal offer. All seven other rows reached SUPPRESSED with no delivery. No delivery was submitted to a relay or mail provider.

The final local JAR supersedes the earlier build with SHA-256 `98f31dcac6efbce27ea677c12a1daef75b47a3b5174b4e9f81f28fd53ae770dd`. The 793 compiled project classes matched the packaged class set byte for byte. The route manifest retained the previous digest and the same 130 operations. Repeating the release test command above with the final build passed 164/164 across 16 classes. Both final suites had zero failures, errors or skips.

## Risks / Rollback

The final authorization precedes the external call. A withdrawal cannot recall a request that already passed that boundary. H2 concurrency and synthetic providers do not establish live delivery or billing. The integration owner verifies the HTTP boundary separately. The deployment hold remains in force. Keep the local API, strict request version and frontend as a matched set. If needed, retire the test package and restore the matching prior local artifacts. No operational access, live data, payment, outgoing mail, backup changes, schema expansion or Git writes occurred.
