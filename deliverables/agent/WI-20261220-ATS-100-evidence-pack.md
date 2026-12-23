# Evidence Pack · WI-20261220-ATS-100

## Summary

QA reconciled the stage 19 independent reviews and candidate reports with a fresh run of the stage 18 release regression configuration. Windows, 2026-12-20 KST, local main 2076274 plus working files.

## Scope / DoD Check

- [x] Match the prior baseline, review findings and corrective tests.
- [x] Confirm candidate and release XML totals independently and disclose overlap.
- [x] Keep operational approval separate from local verification.

## Reference Documents

[Approved REQ](../user/REQ-20261220-ATS-030.md) and [handoff](WI-20261220-ATS-100-handoff.md). Injected Tier 0 core, development, documentation, glossary and frontend standards. Tier 1 quality, security, access and versioning policies. Tier 2 decision entry, evaluation and React references. The affected scope is Java and local evidence.

## Evidence Pointers

- [WI-096 baseline](WI-20261220-ATS-096-evidence-pack.md), [WI-098 access review](WI-20261220-ATS-098-evidence-pack.md) and [WI-099 retry review](WI-20261220-ATS-099-evidence-pack.md). The original 74-case settlement suite did not cover the prior license bridging a renewal, altered retry terms or integration failures masquerading as declines.
- [WI-097 fixes, commands and initial failures](WI-20261220-ATS-097-evidence-pack.md). A test qualifier needed correction before reproduction. Five stale retry cases and six response or history cases failed before the corresponding changes. Four of the five retry cases permitted stale notices. None demonstrated an extra charge.
- [SalesOrderEvidenceIntegrationTest](../../src/salesCandidateTest/java/com/atstudio/atstudio/service/SalesOrderEvidenceIntegrationTest.java) covers five changed-term cases in queuedRetryRequiresOriginalRenewalTerms, four uncertain outcomes in ambiguousRenewalIsNotAConfirmedCardDecline, two same-license cases in renewalDayPreservesEarlierDeliveryUnderSameLicense and two post-approval failures in postNoticeFailureDuringRenewalRecoversOnlyLocalSettlement. These thirteen cases bring the class to 87. For each simulated settlement recovery the call count includes the initial purchase and one renewal. The following logical day finalizes the existing approval once. The queued success can be claimed once.
- [WI-092 regression selection](WI-20261220-ATS-092-evidence-pack.md) supplies the sixteen release test filters. This run used the current working sources.

## Commands and Outputs

PowerShell in the project root. Gradle completed successfully in 64 seconds at 22:13:38 KST.

    $env:ATS_SALES_RELEASE_ID = 'ats-local-18-20261220'
    .\gradlew.bat --offline -PsalesRelease=true --max-workers=3 test --tests '*SalesJourneyTest' --tests '*IntegratedRoutesTest' --tests '*RestrictedSalesTest' --tests '*SalesReleaseTest' --tests '*IntegratedAttachmentPolicyTest' --tests '*SalesRecordingTest' --tests '*EmailServiceTest' --tests '*TossBillingProviderTest' --tests '*PaymentCommandTransactionFenceTest' --tests '*BillingAgreementApplicationServiceTest' --tests '*BillingAgreementCleanupProviderExecutorTest' --tests '*LicenseServiceTest' --tests '*PaymentRecoveryReadServiceTest' --tests '*DownloadServiceTest' --tests '*LicenseControllerTest' --tests '*RecurringRenewalCommandIntegrationTest' --console=plain

QA parsed each TEST-*.xml testsuite root using Python ElementTree and summed tests, failures, errors and skipped per directory. The latest suite timestamps were 13:11:50 UTC for the candidate and 13:13:37 UTC for the release. A tracked whitespace check with git diff --check -- src/main src/salesCandidate src/salesCandidateTest exited 0.

## Tests

| Owner and report directory | Classes | Tests | Failures | Errors | Skipped |
| --- | ---: | ---: | ---: | ---: | ---: |
| WI-097 candidate, build/test-results/test | 16 | 349 | 0 | 0 | 0 |
| WI-100 release variant, build/sales-journey18-java/test-results/test | 16 | 164 | 0 | 0 | 0 |

The 32 focused cases are part of the 349. The two configurations share six classes containing 79 cases. BillingAgreementApplicationServiceTest (19), DownloadServiceTest (11), LicenseServiceTest (7), TossBillingProviderTest (22), PaymentCommandTransactionFenceTest (6) and RecurringRenewalCommandIntegrationTest (14) were present in both reports. Do not sum the runs as distinct coverage.

## Risks / Rollback

The release test task did not rebuild or deploy a boot JAR. The [local HTTP fixture](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesJourney.java#L155) requires an initial SUBSCRIBE proof and the [browser fixture](../../frontend/src/salesRelease/journey.ts#L330) expects one license period. Renewed HTTP delivery and browser history with both periods remain unverified. H2 with synthetic dates and a simulated provider verifies service decisions. No actual scheduler, external approval, payment, refund, email delivery, production or backup operations ran. Uncertain outcomes require reconciliation before charging again.

Release stays on hold. WI-100 only adds the evidence, its [summary](../user/WI-20261220-ATS-100-summary.md) and the local completion status. Reopen the REQ if the reviewed sources change. Use the matched rollback scope in WI-097 for implementation changes.
