# Evidence Pack · WI-20261220-ATS-081

## Summary

The isolated stage 16 sales app now distinguishes already paid access from new billing during a catalog change.

## Scope / DoD Check

- [x] Keep the original annual and monthly quote amounts, the synthetic account, separate stream, pinned file and original plan constraints.
- [x] Preserve the earlier monthly-only admission rule and reject changed checkout conditions. No schema or deployment changes.
- [x] Run the focused release regression set. Integrated MySQL and browser checks belong to [WI-083](WI-20261220-ATS-083-handoff.md).

## Reference Documents

[REQ-025](../user/REQ-20261220-ATS-025.md) and the [handoff](WI-20261220-ATS-081-handoff.md) supply the Tier 0 core, development, documentation, glossary and frontend standards, Tier 1 quality, security, access and versioning rules, and Tier 2 decision and evaluation pointers for se. [WI-080](WI-20261220-ATS-080-evidence-pack.md) records the former restriction.

## Evidence Pointers

- [SalesJourney](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesJourney.java) checks the active Standard plan and the verified fixture buyer. A changed positive integer base price or an entry in subscription_price_changes prevents billing POSTs. Changed-catalog buyer reads and all stage 16 downloads must match one paid order, accepted quote, period, payment, current subscription and grant. Access is checked against the Seoul calendar. The normal transactional license checks remain in force.
- [SalesJourneyTest](../../src/salesReleaseTest/java/com/atstudio/atstudio/config/SalesJourneyTest.java) adds four tests with stubbed catalog and proof results. These cover missing plans, mismatched buyer, checkout denial, legacy release and the unchanged price path.

## Commands and tests

Windows, 2026-12-20 KST, main 2076274 plus worktree.

    $env:ATS_SALES_RELEASE_ID='ats-local-16-20261220'
    .\gradlew.bat --offline -PsalesRelease=true --max-workers=3 bootJar
    .\gradlew.bat --offline -PsalesRelease=true --max-workers=3 test --tests '*SalesJourneyTest' --tests '*IntegratedRoutesTest' --tests '*RestrictedSalesTest' --tests '*SalesReleaseTest' --tests '*IntegratedAttachmentPolicyTest' --tests '*SalesRecordingTest' --tests '*EmailServiceTest' --tests '*TossBillingProviderTest' --tests '*PaymentCommandTransactionFenceTest' --tests '*BillingAgreementApplicationServiceTest' --tests '*BillingAgreementCleanupProviderExecutorTest' --tests '*LicenseServiceTest' --tests '*PaymentRecoveryReadServiceTest' --tests '*DownloadServiceTest' --tests '*LicenseControllerTest'

The first development build was superseded before acceptance to support scheduled price records and remove the two example-only price constraints. Final JAR SHA-256 d15756a3c00cee7c9e87ef5fcc061e4ec069e3c52df0b0d1c12d6ad36eae0030. Both SalesJourney classes matched the test build output byte for byte. JUnit XML showed 146 tests in 15 classes, zero failures, errors or skips.

## Risks and rollback

Synthetic first purchases only. No new-price checkout, renewal scheduling, real provider, real mail, remote system or backup action. A price history row alone is sufficient to hold fresh billing even before its effective date. Discard the local candidate and use the matching prior stage 16 build to revert. Operational status remains HOLD.
