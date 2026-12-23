---
version: 1.0
last_updated: 2026-12-19
project: PRJ-ATS-001
owner: qa-integ
category: evidence-pack
status: stable
dependencies:
  - path: WI-20261219-ATS-028-handoff.md
    reason: Work boundary and injected evidence
  - path: ../user/REQ-20261219-ATS-011.md
    reason: Approved local design review
---

# Evidence Pack · WI-20261219-ATS-028

## Summary

2026-12-19 KST · qa-integ · Windows local main `2076274` plus worktree changes. Reviewed recurring billing, contract evidence, refund calculations and access corrections. The two deliverables contain design recommendations only.

## Scope / DoD Check

- [x] Trace terms, prior decisions, checkout, dates, price revisions, renewals, cancellation, refunds and rights.
- [x] Distinguish policy, sample prices, actual code paths and proposed controls. Verify sample arithmetic.
- [x] Identify launch blockers, recovery paths and prospective acceptance cases for WI-030.

## Reference Documents (Tier 0-2)

Injected via [WI-028](WI-20261219-ATS-028-handoff.md) under `.claude/config/context-injection-rules.json`, qa-integ, cross-layer review, required tiers [0, 1]. Project tag ATS per `.claude/config/workspace.json`.

| Tier | Pointers | Use |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Audit, testing, terminology |
| 1 | docs/policies/{security-policy,quality-gates}.md | Handling and acceptance |
| 2 | docs/index.md, docs/design/, docs/ui/atstudio-front-list.md, REQ-20261219-ATS-011, REQ-20261104-ATS-002, REQ-20261212-ATS-001/002, REQ-20261213-ATS-019, WI-20261213-ATS-130 evidence | Scope, UI, hold and trial boundary |
| 2 | REQ-20261201-ATS-004, WI-20261212-ATS-007 summary and MA-verified private terms and privacy extracts under build/WI-20261212-ATS-007, WI-20261219-ATS-017–020 and 024–026 summaries and evidence | Prior decisions, original paragraph references, candidate isolation |
| 2 | frontend/src, src/main, scripts/deployment | Local implementation and configuration checks |

## Evidence Pointers

Authored only [the Korean summary](../user/WI-20261219-ATS-028-summary.md) and this pack. Java paths start at `src/main/java/com/atstudio/atstudio/`, UI paths at `frontend/src/pages/`. References below use the reviewed local files.

### Decisions and scope

- Terms Arts. 2(10), 3(4–6), 9–10, 16, 20, 20-2, 21 and P297–301. The final user clarification supplied by MA preserves existing videos lawfully made and first published during coverage, within their original scope. At normal expiry deny new use and repeat downloads immediately. Channel removal can proceed separately. Preserve prior grants. Business STANDARD covers ordinary own-channel videos only, excluding advertising and client deliveries. Art. 21(9) governs a fully refunded license. Partial refunds alone do not trigger blanket rights removal.
- `docs/SR/SR-78.md:11–17`, REQ-20261124-ATS-003 and WI-20261124-ATS-006 summary support access through the paid end date after voluntary cancellation. REQ-20260517-ATS-002 lines 115, 121, 130 uses retry wording. WI-20260517-ATS-011 lines 13–17, current code and final clarification specify **three total attempts**, grace through D+3 on confirmed renewal failure. No extra grace after expiry. External publication rights during failed-payment grace remain unspecified.
- `docs/design/payment-refund-receipt-settlement-policy.md:83–147,199–241,702–726` retains audited ADMIN initiation, approval and execution with separate manual access correction. A mandatory second person above a threshold remains undecided. WI-20261201-ATS-008 lines 15–17 and WI-20261212-ATS-007 lines 23–25 supersede the numerical example in Art. 21(7). The original text would yield 749,250 KRW. The selected monthly rate yields 699,300.
- Privacy Arts. 3, 5 and 9, P83–93, P150–164, P178–190 and P225–227 still need reconciliation with the selected Toss flow, transaction evidence and retention. REQ-20261212-ATS-001 lines 16–17 exclude pilot carryover. `scripts/deployment/toss_sales_preflight.py:22–41` checks inputs. WI-024–026 cover an isolated payment-off candidate, UI and proxy controls. Keep trial identities, keys, grants, orders and pending mail out of sales. Hold purchases for unavailable benefits.

### Checkout and calendar

1. `src/main/resources/seed.sql:17–22`, `entity/Subscription.java:63–78`, `public/SubscriptionPlanPage.tsx:110–139,167–168,458–491`, `subscriber/SubscriptionPaymentPage.tsx:40–46,457–476,565–592,710–712,747–841,981–989`. Annual display floors annual/12. Expose total, equivalent and deduction rate separately. Reconcile live catalog revisions and grant limits before opening. The FAQ overstates continuing rights.
2. `dto/payment/BillingAgreementPrepareRequest.java:9–18` has plan, cycle and purpose. `BillingAgreementConfirmRequest.java:8–13` has order, authorization credential, customer reference and amount. `src/main/resources/schema.sql:113–122,514–546` separates signup and orders. `service/BillingAgreementPrepareTransactionService.java:45,111–158,251–275` checks intent, class and business eligibility. Preparation precedes the five UI choices. Proposed order evidence before provider authorization includes owner, offer and rights revision, price table, monthly regular rate, period, charge and renewal schedule, conditions, rendered policy versions, five individual choices, distinct recurring assent and trusted server time. Recheck on callback. Never copy authentication secrets into consent records. Verify eligibility under Arts. 4 and 20.
3. `service/BillingAgreementApplicationService.java:124–142`, `entity/PaymentOrder.java:156–157,268`, `service/PaymentReceiptEvidenceService.java:115,198–207` and `service/PaymentCommandTransactionService.java` (PCT) lines 179–224, 598–635, 749–761, 793–810, 1433–1444. A prepared checkout expires at 15 minutes. Zero-value registration reactivates the agreement without a purchase. Initial access uses local finalization date, expected renewal uses preparation date, renewal uses scheduled period start. Record original approval instant and offset separately, including delayed recovery. `entity/enums/BillingCycle.java:8–12` uses calendar addition. Pin one business clock. Test 2027-01-31 approval versus 02-01 completion, month ends and leap day.
4. `service/PricingConsentService.java:40–56,67–134,163–205`, `entity/SubscriptionPriceChange.java:30–32`, PCT 279–293, 364–380 and 831–846. Increases are scheduled 1–30 days ahead. Decisions span E−30 through E−1. Check latest choice for the effective revision at claim and before each submission. Verify declined, absent and withdrawn choices, later plan selection and a new contract separately. D−3 reminders do not grant consent.
5. `service/UserSubscriptionService.java:144–251,257–270,290–358`, `entity/UserSubscription.java:73–98`, `entity/BillingAgreement.java:225–251`, `service/BillingAgreementCleanupTransactionService.java:81–98`. Cancellation stops renewal and may retain both key and pending selection. Plan edits can resume renewal. Require truthful next terms on resumption. Immediate upgrades preserve the period. Cadence switches and downgrades await successful renewal. `service/UtilService.java:194–233`, PCT 1102–1120 and `subscriber/SubscriptionManagePage.tsx:753–817` show current-cycle proration and optional next-price fields. Bind immediate charge and next offer to a server quote and reject stale acceptance across midnight. Decide allocation across original and upgrade orders before applying annual deductions.
6. `service/SubscriptionScheduler.java:64–114` schedules renewal at 00:00, stale order sweep at 00:10 and expiry at 00:30 in the configured zone. `repository/UserSubscriptionRepository.java:44–58` includes the end date. `repository/BillingAgreementRepository.java:24–52`, `service/RenewalNoticeService.java:36–76`, PCT 249–295, 320–350, 534–549, 938–949, 1123–1139 and `service/RecurringRenewalService.java:97–110,173–190` tie notices, first attempts, retries and authorization to current access. Moving only the end date to D−1 could suppress all three. Separate scheduled period, charge eligibility, retry deadline and access end. Serialize expiry, claim and recovery by agreement and period. Re-read the latest cancellation, withdrawal, price consent and refund hold before submission. Keep cancellation and consent withdrawal available during recovery. Prevent expiry from discarding pending work or authorizing a new charge. Assign exactly one rights tier at the handover.

### Refund and reconciliation

- Terms Art. 21(2–8) and `service/BillingNotices.java:104–118`. Record document receipt, later supply start, request evidence, notice, preview opportunity and actual use. Public stream and failed transfers alone must not determine rejection. Route nonconformance, duplicate charges, defects, rights failures and minor cancellation separately. Monthly review depends on supply and usage. Publish intake, evidence and handling timeline. The contractual seven-day request window differs from the processing timetable. WI-030 owns separate statutory review.
- `controller/AdminPaymentController.java:182–226`, `admin/PaymentOperationsPage.tsx:1007–1061,1141–1229`, `service/AdminPaymentRefundService.java:44–50,77–115,127–204,231–235,257–272`. Reserved sums include requested, approved, processing, succeeded and pending. For a single case with no unresolved matching request, we propose capping the unpaid approved award by the remaining source-payment balance after reservations. Re-read under lock and reject a duplicate case, missing grounds or fractional KRW. `dto/payment/AdminPaymentRefundCreateRequest.java:10–14` requires at least 1 KRW. `service/payment/provider/recurring/TossBillingProvider.java:726–727` uses exact integral conversion. A zero award has no provider call.
- `service/PaymentReconciliationService.java:81–85,561–617` and `PaymentReconciliationTransactionService.java:225–259` check exact charge evidence. Refund success in `TossBillingProvider.java:449–483,524–563` only requires matching order and nonblank last transaction key after response checks. It serializes cancellation details without matching the exact line amount, final status and balance. Require the correct payment reference and unique cancellation transaction, amount, status and remaining balance before success, notices or corrections. Hold missing or conflicting evidence.
- `service/PaymentRefundTransactionService.java:36–45,68–110,125–159,179–222,304–323`. A processing claim can be reclaimed at 15 minutes. Pending or stale recovery can mutate under the same key only before 24 hours **from refund creation** under this local rule. The initial approved execution is separate. At the limit, `LOOKUP_ONLY` records pending and an incident in the reviewed path. It does not itself prove a provider lookup. Reconcile before any further mutation. Neither interval sets a customer-facing deadline.
- `service/AdminPaymentEntitlementCorrectionService.java:124–165,178–260,304–329` requires succeeded refund and explicit target, rechecks state and optionally cancels the local agreement. `entity/License.java:9–34`, `service/DownloadService.java:71–102` and `service/UserService.java:211–234` show per-user/track reuse and ordinary withdrawal deletion risk. Record immutable period and grant linkage before losing evidence. Prevent new grants on a fully reversed period while correction is pending. Preserve unrelated purchases and prior valid content. Reconcile settlement, receipt, provider, rights and mail independently. Retry failed local correction only after checking current state.

## Commands and outputs

Read-only `git branch --show-current`, `git rev-parse --short HEAD`, `git status --porcelain=v1 -uno`, `rg -n` and bounded PowerShell `Get-Content -Encoding UTF8` yielded the cited locations. MA owns the original HWP comparison. No original text or private identifiers copied.

## Tests

- Computed with in-memory JavaScript from seed rows 17–22. For each annual amount P and regular month M, evaluate `max(0, P − M × n − usedExtras)` for n in 0, 1, 3, 9, 10, 11. At 3 months with zero extras the six results in seed order were 69,300 / 139,300 / 209,300 / 139,300 / 349,300 / 699,300 KRW. All reach zero at 10 months. Premium business after one distinct 20,000 extra and 100,000 already paid on this award gives 579,300 more. No minimum first month. Anniversary clamping remains a proposed boundary rule.
- Checked positive HALF_UP twice against direct whole-unit rounding using integer ratios. With 29 of 366 days left, a 100,000 upgrade difference gives 7,923.497… → 7,923.50 → 7,924 versus 7,923 directly. This difference affects upgrades only.
- Future acceptance tests should cover both sides of the seven-day cutoff with delayed supply, missing notice, failed delivery and a separate exception. Test all 12 offers, cancellation before D and during retries, D+3 versus D+4, stale replies, 00:30 races, partial and cumulative full refunds, wrong cancellation amount, duplicate recovery, zero awards, withdrawal and new subscription after reversal. Expect one ledger effect per event and no duplicate charge, cancellation, grant or notice.
- No application tests run. WI-20261201-ATS-009 evidence lines 160–164 records MA's December 2 isolated TEST charge, grant, one notice, reversal and key removal. WI-024–026 cover candidate restrictions. Neither establishes LIVE acceptance.

## Risks / Rollback

WI-030 should retain the manual workflow and resolve calendar boundaries, monthly criteria, upgrade allocation and external use during failed-payment grace. Hold affected sales on unresolved provider evidence or mismatched prices, rights or notices. No runtime rollback applies. Withdraw only these two review documents if superseded.
