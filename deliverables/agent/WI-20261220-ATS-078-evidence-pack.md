# Evidence Pack · WI-20261220-ATS-078

## Summary

On 2026-12-20 KST, se reproduced and fixed refund calculation against a divergent paid-period copy on Windows, main 2076274 with local working files. [Request](../user/REQ-20261220-ATS-024.md) · [Summary](../user/WI-20261220-ATS-078-summary.md)

## Scope / DoD Check

- [x] Independently review the annual fixture in [075](WI-20261220-ATS-075-evidence-pack.md), consent, billing date, grant and refund paths.
- [x] Reconcile original monthly price and dates at refund preview, reservation and before a fresh cancellation attempt. Keep lookup-only recovery for uncertain provider outcomes.
- [x] Rebuild the local 16 JAR, rerun affected Java tests and the complete prior 075 regression set. Preserve 14r and HOLD.

## Reference Documents

The [handoff](WI-20261220-ATS-078-handoff.md) supplies Tier 0 core, development, documentation, glossary and frontend standards. Tier 1 covers quality gates, security, access control and versioning. Tier 2 covers the decision index, evaluation template and React guidance. Role se worked on the Java candidate and local tests. WI-079 and WI-080 own separate integrated checks and reconciliation.

## Evidence Pointers

- [SalesJourney](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesJourney.java#L86) restricts the annual journey to the isolated fixture. The command guard keeps 14r monthly-only. Authentication, buyer, accepted quote and exact stored amount are checked before charging by the existing transaction path.
- [SalesOrderEvidence](../../src/salesCandidate/java/com/atstudio/atstudio/service/SalesOrderEvidence.java#L191) copies the accepted purchase quote for a new order or the terms captured at renewal. [SalesPeriodGrant](../../src/salesCandidate/java/com/atstudio/atstudio/service/SalesPeriodGrant.java#L38) binds the effective approval day. The catalog can change after checkout.
- [SalesRefundPolicy](../../src/salesCandidate/java/com/atstudio/atstudio/service/SalesRefundPolicy.java#L101) now joins the paid period to the corresponding grant and source. It rejects conflicting ownership, cycle, amount, price version, monthly list price, term or consent. It checks the Seoul approval date and receipt order, accounts for a delayed renewal and permits documented shorter grants. This shared check also applies to manual nonduplicate refunds. No change to the refund arithmetic, duplicate-charge handling, schema, routes or live configuration.
- [Order tests](../../src/salesCandidateTest/java/com/atstudio/atstudio/service/SalesOrderEvidenceIntegrationTest.java#L597) use a synthetic renewal and a historical checkout timestamp with UTC approval at Seoul midnight. [Refund tests](../../src/salesCandidateTest/java/com/atstudio/atstudio/service/SalesRefundTest.java#L143) reject an annual average substituted for the accepted monthly list price, including a request for the exact incorrect amount. Existing concurrency coverage checks a delivery after receipt. [Math tests](../../src/salesCandidateTest/java/com/atstudio/atstudio/service/SalesRefundMathTest.java#L18) include leap days, month ends, extras, prior returns and the zero floor.

## Commands & Outputs

Run Gradle variants sequentially in separate PowerShell invocations.

    .\gradlew.bat --offline -PsalesCandidate=true --max-workers=3 test --tests '*SalesRefundTest' --tests '*SalesRefundMathTest' --tests '*SalesOrderEvidenceIntegrationTest' --tests '*SalesLicenseEvidenceTest' --tests '*SalesChargeVerificationTest' --tests '*SalesRefundVerificationTest'
    $env:ATS_SALES_RELEASE_ID='ats-local-16-20261220'
    .\gradlew.bat --offline -PsalesRelease=true --max-workers=3 bootJar
    .\gradlew.bat --offline -PsalesRelease=true --max-workers=3 test --tests '*SalesJourneyTest' --tests '*IntegratedRoutesTest' --tests '*RestrictedSalesTest' --tests '*SalesReleaseTest' --tests '*IntegratedAttachmentPolicyTest' --tests '*SalesRecordingTest' --tests '*EmailServiceTest' --tests '*TossBillingProviderTest' --tests '*PaymentCommandTransactionFenceTest' --tests '*BillingAgreementApplicationServiceTest' --tests '*BillingAgreementCleanupProviderExecutorTest' --tests '*LicenseServiceTest' --tests '*PaymentRecoveryReadServiceTest' --tests '*DownloadServiceTest' --tests '*LicenseControllerTest'

The new guard test on the prior code failed at SalesRefundTest line 156 because preview accepted the inconsistent price. The first revised suite had one fixture assertion failure in 152 tests. The shared setup already prepared a premium order before the test prepared Standard, so two prepares, one confirmation and one charge are expected. A parallel Gradle run lost a release class during discovery while switching build variants. The JAR contained the class. The two final test runs were sequential. Compiler deprecation and unchecked warnings remain.

## Tests

| Local result | Count | Errors, failures, skips |
|---|---:|---:|
| build/test-results/test, 6 candidate classes | 152 | 0 |
| build/sales-journey16-java/test-results/test, 15 release classes | 142 | 0 |

The annual order at 2024-01-31 00:00 KST expires 2025-01-31. After a catalog edit from KRW 9,900 to KRW 12,900 the KRW 99,000 purchase returned estimates of KRW 79,200 on April 29 just before midnight and KRW 69,300 on April 30 and May 17. Corrupting the paid-period copy to KRW 8,250, changing the consented start or shortening the grant without evidence blocked calculation. A renewal retained KRW 99,900 after the catalog moved to KRW 199,900. Conflicting renewal terms were rejected.

Python zipfile compared all 791 project classes under BOOT-INF/classes/com/atstudio/atstudio/ in the new JAR against build/sales-journey16-java/classes/java/main with zero differences. Before switching Gradle variants, all four SalesRefundPolicy classes also matched the candidate test binaries under build/classes/java/main.

| Local archive | SHA-256 |
|---|---|
| ats-local-16-20261220 release JAR | 2b63d8b8998fde29521dcb8f39a658677a656bd91f3d0f7d1b2b974c9c090936 |
| Preserved 14r JAR | 45eebb13f2c52b57d047519a399f853be5e7d6e3546f546758e04924fcde8f02 |

## Risks / Rollback

H2, JUnit and synthetic provider evidence only. The Java checks detect disagreement between stored records. They do not authenticate a coordinated rewrite of all records. A missing source for historical orders now requires manual reconciliation. Stop the local 16 fixture and retain HOLD if evidence is incomplete. No external payment, refund, mail, live records, backup or Git changes.
