---
version: 1.0
last_updated: 2026-12-20
project: PRJ-ATS-001
owner: cr
category: evidence-pack
status: stable
related_wi: WI-20261220-ATS-003
---

# Independent notice review for WI-20261220-ATS-003

## Summary

Local Windows review on 2026-12-20 KST, main 2076274 plus the shared working tree. Compared sales billing instructions to current charge, refund and entitlement handling. No operational changes.

## Scope / DoD Check

- [x] Check reminders, late approvals, final declines, mutable retry instructions, cancellation and cumulative returns against the corresponding service paths.
- [x] Repair discrepancies locally and add unit, H2 and mock delivery regression cases.
- [x] Preserve order evidence text, prior transaction boundaries, release gates and trial labeling. The ordinary and rehearsal cancellation copy also drops its unconditional promise of downloads.

## Reference Documents

The [handoff](WI-20261220-ATS-003-handoff.md) supplies the context under the cr and testing rules in `.claude/config/context-injection-rules.json`. Tier 0 includes the core, development, documentation, glossary and evidence standards in `docs/standards/`. Tier 1 includes the quality, security and access-control policies in `docs/policies/`. Tier 2 includes `docs/index.md`, the [approved request](../user/REQ-20261220-ATS-001.md), [notice review](../user/WI-20261219-ATS-029-summary.md), [decision record](WI-20261219-ATS-030-evidence-pack.md), [sales terms](../user/WI-20261219-ATS-043-summary.md) and [implementation](WI-20261219-ATS-045-evidence-pack.md). The later user decision limits D+3 to collection retries.

## Evidence Pointers

Paths relative to `src/main/java/com/atstudio/atstudio/` unless specified.

- `service/RenewalNoticeService.java` reminder and reminderAtDispatch. The previous identity varied by plan and price, which could deliver another ordinary reminder after a plan change. Sales now keys the event by member, agreement and due day. The claim rechecks D−3, consent, eligibility and the current offer. It can replace the details only for the same pending identity in `entity/BillingMailNotice.java` and `service/mail/BillingMailOutbox.java`. A new decision after dispatch uses its own change event. The D−3 notice uses the same cancel path as the quote through `service/OrderEvidence.java` and `src/salesCandidate/java/com/atstudio/atstudio/service/SalesOrderEvidence.java`.
- `service/RenewalNoticeService.java` retryStillScheduled and `service/mail/BillingMailOutbox.java` claim. Recheck sales retry predictions against the first failed attempt, owner, active terms, current approved price, remaining scheduled date and original event. A later recovery, cancellation, changed terms or expired prediction suppresses the stale instruction. Completed financial receipts remain distinct.
- `service/PaymentRefundTransactionService.java` recordSuccess and `service/BillingNotices.java` refund. Sum confirmed amounts for the payment after recording the current result. Distinguish partial refunds, the final full reversal and a separately evidenced duplicate. The full reversal includes file deletion and publication remedies. Ordinary annual terminations state the original renewal anchor and actual approval boundary for late charges. No arithmetic in the settlement engine changed.
- `service/BillingNotices.java` payment and cancellation. A first approval after the renewal day now explains the unchanged period anchor even without a second attempt. Cancellation does not promise blocked downloads. Inspected `service/AdminPaymentEntitlementCorrectionService.java` executeCorrection and SalesPeriodGrant.apply. A historical correction still cannot generate an unrelated current-pass change notice.

## Commands & Outputs

Use the repository root and local dependency cache. Test DB fixtures are isolated and the mail transport is mocked.

```powershell
.\gradlew.bat --offline --no-configuration-cache "-PsalesCandidate=true" test --tests '*PaymentRefundResilienceIntegrationTest' --tests '*SalesBillingNoticeTest' --tests '*BillingMailOutboxIntegrationTest' --tests '*RecurringRenewalCommandIntegrationTest' --tests '*B2BillingNoticeTest' --tests '*SalesOrderEvidenceIntegrationTest' --tests '*SubscriptionSchedulerTest' --tests '*SalesLicenseEvidenceTest' --tests '*AdminPaymentEntitlementCorrectionServiceTest' --tests '*RecurringRenewalServiceTest' --tests '*EmailServiceTest' --tests '*BillingAgreementCleanup*Test' --console=plain
```

## Tests

1. Before the fix, the new H2 test `src/test/java/com/atstudio/atstudio/service/PaymentRefundResilienceIntegrationTest.java` salesReceiptCountsConfirmedReturnsOnceAndDirectsRemediesOnlyAtFullRefund failed. A 9,900 KRW payment returned as 9,800 and 100 had no cumulative total or publication guidance. The test uses the recorded-result path with the sales policy selector mocked, without executing provider calls.
2. The 12-class run passed 192 tests with no failures, errors or skips. It includes the corrected H2 case, `src/test/java/com/atstudio/atstudio/service/mail/BillingMailOutboxIntegrationTest.java` for refresh, suppression and deduplication, and `src/salesCandidateTest/java/com/atstudio/atstudio/service/SalesBillingNoticeTest.java` for monthly and yearly reminders, late approval, cancellation, refund types and retry state.
3. After tightening retry checks for a changed cycle, price, billing key and elapsed date, the eight SalesBillingNoticeTest cases passed. These results overlap. The parent regression XML at 00:16:41 KST showed 9 SalesBillingNoticeTest, 12 B2BillingNoticeTest, 9 BillingMailOutboxIntegrationTest and 15 PaymentRefundResilienceIntegrationTest cases passing, including the final ordinary cancellation copy.

## Joint verification addendum

2026-12-20 KST, MA, local synthetic checks covering WI001–003. Final Gradle XML showed 831 passed, zero failures, errors or skips. This includes the above mail regression cases. The MA also reported 776 Vitest tests passing in 30 files including the TrialSessionBoundary fix, ESLint and Prettier on 13 TypeScript files, typecheck and build:sales-candidate. Headless Chrome checked /subscriptions and /signup at 1366, 375 and 320 pixels without writes. Three independent synthetic test_billing_relay.py tests passed. All seven checkout text comparisons and seven packaged class comparisons matched. These checks do not establish provider acceptance or receipt.

## Risks / Rollback

Inspection and synthetic tests cover application decisions at claim time. They cannot recall an already claimed message or verify real receipt, SENS, Toss, a live scheduler or provider records. No migration of preexisting queued trial messages is included. Withdraw only this WI's notice, selector, identity and test edits together, preserving earlier stage changes. Keep prior mail and payment records.
