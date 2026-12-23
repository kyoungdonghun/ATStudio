# Evidence Pack · WI-20261220-ATS-084

## Summary

Independent Java review found a cancellation status mismatch and incomplete approval and repeat-delivery checks in the local sales candidate.

## Scope / DoD Check

- [x] Review [081](WI-20261220-ATS-081-evidence-pack.md) against the subscription repository, payment service and transactional license checks.
- [x] Preserve access for the remaining paid period and reject inconsistent records. Preserve the original purchase and release restrictions.
- [x] Exercise candidate and release suites separately. MA owns the disposable MySQL and Chrome observations in [087](WI-20261220-ATS-087-handoff.md).

## Reference Documents

The [084 packet](WI-20261220-ATS-084-handoff.md) and [REQ-026](../user/REQ-20261220-ATS-026.md) supplied Tier 0 core, development, documentation, glossary and frontend standards, Tier 1 quality, security, access and versioning rules, Tier 2 decision index, evaluation template and UI pointers. The cr role followed the project context injection rules. The dated decision index precedes this candidate. The current review uses the 081 through 083 completion records.

## Evidence Pointers

- [SalesJourney](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesJourney.java#L143) now matches a paid CANCELLED period as well as ACTIVE. Changing the price does not extend the end date. A return to the initial catalog price also triggers a check of existing subscription evidence. The original registration query with no subscription still reaches the normal handler.
- [Approval comparison](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesJourney.java#L185) checks the original order, agreement, payment, approval instant, consent window, confirmation, price and rights fields. [TossBillingProvider](../../src/main/java/com/atstudio/atstudio/service/payment/provider/recurring/TossBillingProvider.java#L546) stores different fields for direct charge and reconciliation. A present payment key must match. A missing key requires KRW. Both require the order and payment transaction IDs to agree exactly. This compares persisted evidence, without contacting the provider.
- [SalesLicenseEvidence](../../src/salesCandidate/java/com/atstudio/atstudio/service/SalesLicenseEvidence.java#L137) only refreshes the same-order timestamp if the quote link and original payment period end remain consistent. Renewal and upgrade grants without quotes require null on both sides. A corrected entitlement end remains separate.
- [Release regression](../../src/salesReleaseTest/java/com/atstudio/atstudio/config/SalesJourneyTest.java#L41) uses real H2 joins for the payment proof, including a leap-day start and equivalent UTC and Seoul approval times. [License tests](../../src/salesCandidateTest/java/com/atstudio/atstudio/service/SalesLicenseEvidenceTest.java#L234) check that invalid repeat delivery leaves the timestamp untouched.

## Commands & Outputs

Windows, 2026-12-20 KST, main 2076274 plus existing local changes. Run the following sequentially from the root.

~~~powershell
$env:ATS_SALES_RELEASE_ID='ats-local-16-20261220'; .\gradlew.bat --offline -PsalesCandidate=true --max-workers=3 test --tests '*SalesLicenseEvidenceTest' --tests '*SalesOrderEvidenceIntegrationTest' --tests '*SalesRefundTest' --tests '*SalesRefundMathTest'
$env:ATS_SALES_RELEASE_ID='ats-local-16-20261220'
.\gradlew.bat --offline -PsalesRelease=true --max-workers=3 bootJar
$env:ATS_SALES_RELEASE_ID='ats-local-16-20261220'; .\gradlew.bat --offline -PsalesRelease=true --max-workers=3 test --tests '*SalesJourneyTest' --tests '*IntegratedRoutesTest' --tests '*RestrictedSalesTest' --tests '*SalesReleaseTest' --tests '*IntegratedAttachmentPolicyTest' --tests '*SalesRecordingTest' --tests '*EmailServiceTest' --tests '*TossBillingProviderTest' --tests '*PaymentCommandTransactionFenceTest' --tests '*BillingAgreementApplicationServiceTest' --tests '*BillingAgreementCleanupProviderExecutorTest' --tests '*LicenseServiceTest' --tests '*PaymentRecoveryReadServiceTest' --tests '*DownloadServiceTest' --tests '*LicenseControllerTest'
~~~

## Tests

The original candidate failed both new repeat cases. A cleared quote and an end pushed out by one day both permitted a timestamp update. After correction all four candidate classes passed 98 tests. The initial release fix passed its direct-charge checks, but failed the newly added reconciliation fixture because the lookup omits the payment key. After adjusting the comparison, the 15 release classes passed 147 tests including the 15 journey tests. Both final suites had zero failures, errors and skips.

One intermediate bootJar attempt failed to create the archive. The previous hash was preserved and the file was available for exclusive access before the successful retry. The intermediate direct-only JAR was superseded. Final SHA-256 was `7788b3c892a735f62c59279fd5a15eb162b0805a66986c13185417183a696b51`. Three packaged classes for SalesJourney and SalesLicenseEvidence matched the release test build byte for byte.

## Risks / Rollback

The synthetic checkout supports only the pre-existing local plan and purchase restrictions. No live repricing, new merchant purchase, cancellation endpoint, renewal, remote read, mail, or backup work. The tests compare internal records, and do not prove integrity after a coordinated rewrite. Stop the local harness and revert only the changes in the four Java files above if required. Rebuild the matching candidate and preserve the production hold.
