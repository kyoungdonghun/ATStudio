# Evidence Pack · WI-20261220-ATS-098

## Summary

CR reviewed the pre-remediation working tree on Windows, main 2076274, 2026-12-20 KST. The entitlement projection can mislabel the day before renewal as a correction in license history. The prior test did not span both paid periods with one license.

## Scope / DoD Check

- [x] Followed renewal settlement through grant, download, history and annual refund evidence.
- [x] Reported the discrepancy and missing test coverage to MA and the WI-097 owner for local remediation.

## Reference Documents

[REQ-030](../user/REQ-20261220-ATS-030.md) · [Handoff and MA-injected tiers](WI-20261220-ATS-098-handoff.md) · [Original tests](WI-20261220-ATS-096-evidence-pack.md)

Tier 0 covers core principles, development, documentation, glossary and frontend standards. Tier 1 covers quality, security, access control and versioning. Tier 2 contains the decision index, evaluation template and React guidance. WI-096 is the baseline for this review.

## Evidence Pointers

Source paths and line references describe the reviewed state before WI-097 fixes.

1. [SalesPeriodGrant.bind](../../src/salesCandidate/java/com/atstudio/atstudio/service/SalesPeriodGrant.java#L45) derives the start of access from the Seoul approval date. For a same-day renewal it closes the old daily projection on the previous date and marks it replaced. A later approval keeps the old paid end. [DownloadService.download](../../src/main/java/com/atstudio/atstudio/service/DownloadService.java#L69) also requires a current grant on redelivery. The new payment period, activation and delivery record have distinct dates.
2. [SalesLicenseEvidence.history](../../src/salesCandidate/java/com/atstudio/atstudio/service/SalesLicenseEvidence.java#L166) returned the internal valid_until directly. [LicenseDetailPage](../../frontend/src/pages/subscriber/LicenseDetailPage.tsx#L256) labeled any difference from endsOn as a corrected end. With an original download at 08:00 and renewal approved at 09:00 on the due date, this shows a correction before the actual download. Preserve the internal non-overlap invariant and the replacement timestamp. Distinguish real refund decisions, revocation and delayed renewals. Check the same license before and after renewal and ensure only one new period is attached even after redelivery.
3. [SalesOrderEvidenceIntegrationTest](../../src/salesCandidateTest/java/com/atstudio/atstudio/service/SalesOrderEvidenceIntegrationTest.java#L436) originally shifted subscription, paid period and entitlement dates without shifting the accepted quote, original approval and purchase-period dates. The initial proof would fail the original subscription joins in [SalesLicenseEvidence.eligible](../../src/salesCandidate/java/com/atstudio/atstudio/service/SalesLicenseEvidence.java#L78). Both recording calls in WI-096 used the same new grant. [SalesLicenseEvidenceTest](../../src/salesCandidateTest/java/com/atstudio/atstudio/service/SalesLicenseEvidenceTest.java#L364) separately checked recovery and daily non-overlap.
4. [SalesRefundPolicy](../../src/salesCandidate/java/com/atstudio/atstudio/service/SalesRefundPolicy.java#L101) cross-checks price version and monthly list price against the source order, checks approval date against activation, and uses the period start for whole-month calculations. The retry access date can be later than the cycle start. The original test projected a three-month amount separately from current preview.
5. [SalesJourney.paidAccess](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesJourney.java#L155) and the [fixture page](../../frontend/src/salesRelease/journey.ts#L330) require an initial purchase and a single period in the restricted local browser journey. Keep these fixture constraints. A service proof alone cannot establish renewed HTTP downloads.

## Commands and Outputs

Read-only Get-Content, rg and git rev-parse --short HEAD were used to trace the above paths and prior test reports. Changes in this WI comprise this record and its [summary](../user/WI-20261220-ATS-098-summary.md).

## Tests

Static review only. WI-097 owns reproduction, changes and execution. WI-100 reconciles the final results.

## Risks / Rollback

No runtime state was changed. To revert this review, remove only the two review records. No build, deployment, backup, live payment, refund or mail was performed.
