# Evidence Pack · WI-20261220-ATS-099

## Summary

RE traced the local renewal worker, its handling of provider results and the retry notice claim against the stage 19 tests. This records pre-fix observations on Windows, 2026-12-20 KST, main 2076274 with working files.

## Scope / DoD Check

- [x] Trace the service boundaries of the ten cases in WI-096.
- [x] Report two additional cases and reproduction inputs to MA and WI-097.

## Reference Documents

[Handoff and tier injection](WI-20261220-ATS-099-handoff.md), [approved scope](../user/REQ-20261220-ATS-030.md) and [WI-096](WI-20261220-ATS-096-evidence-pack.md).

Tier 0 includes the core, development, documentation, glossary and frontend standards under docs/standards. Tier 1 includes quality, security, access control and versioning policies under docs/policies. Tier 2 includes docs/index.md, docs/templates/eval-report-template.md, the React guidance and WI-057 through WI-096 as applicable. The review affected no UI.

## Evidence Pointers

The original [SalesOrderEvidenceIntegrationTest](../../src/salesCandidateTest/java/com/atstudio/atstudio/service/SalesOrderEvidenceIntegrationTest.java) methods scheduledIncrease, unapprovedIncreaseStopsBeforeCharging and acceptedIncreaseSettlesOnceAndBindsNewPeriod simulate dates and call the renewal service. Their charge counts include one initial purchase. Double finalization and scanning again test replay. Direct license evidence recording does not test delivery over HTTP. The separate retriesDoNotExtendAccessAndThirdDeclineStops invokes command methods directly.

1. The original [retryStillScheduled](../../src/main/java/com/atstudio/atstudio/service/RenewalNoticeService.java) compared amount and consent, but did not compare the frozen terms checked in [captureTerms](../../src/salesCandidate/java/com/atstudio/atstudio/service/SalesOrderEvidence.java) on a later attempt. A changed stored price version alone can leave the message claimable when the attempt is blocked. The failed order and retry date can remain eligible for another scan after a thrown validation error. Reproduce using a first confirmed decline, mutate only the isolated price version, claim the queued notice, then process the next day twice. Require no stale notice, no extra provider call, unchanged paid end and no repeated work on that invalid snapshot.
2. In [TossBillingProvider.charge](../../src/main/java/com/atstudio/atstudio/service/payment/provider/recurring/TossBillingProvider.java), local configuration or processing errors return failure results independently of [ChargeVerification.declined](../../src/main/java/com/atstudio/atstudio/service/payment/provider/recurring/ChargeVerification.java). The original [chargeClaim](../../src/main/java/com/atstudio/atstudio/service/RecurringRenewalService.java) passed all negative results to recordRenewalProviderFailure as confirmed failures. Simulate TOSS_SECRET_KEY_MISSING, TOSS_BILLING_CHARGE_INVALID and TOSS_BILLING_CHARGE_ERROR separately from a confirmed REJECT_CARD_PAYMENT. Check no automatic repeat, no card decline guidance or extra settlement on unconfirmed outcomes. The initial retry fixture used a generic synthetic DECLINED value.

## Commands and Outputs

PowerShell Get-Content and rg traced the files above plus [claimRenewal and recordRenewalProviderFailure](../../src/main/java/com/atstudio/atstudio/service/PaymentCommandTransactionService.java), [candidate scans](../../src/main/java/com/atstudio/atstudio/repository/BillingAgreementRepository.java) and [mail claim](../../src/main/java/com/atstudio/atstudio/service/mail/BillingMailOutbox.java).

## Tests

Read-only source comparison. WI-097 owns reproduction, fixes and automated runs. WI-100 reconciles final evidence. No new pass count is claimed here.

## Risks / Rollback

Synthetic services cannot prove actual timing or external settlement. No live calls, builds, Git writes, operational or backup changes. Only this evidence and its companion summary were created. To undo documentation, retire this pair.
