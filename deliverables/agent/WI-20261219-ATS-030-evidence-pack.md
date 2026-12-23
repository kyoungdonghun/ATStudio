---
version: 1.0
last_updated: 2026-12-19
project: PRJ-ATS-001
owner: docops
category: evidence-pack
status: stable
dependencies:
  - path: WI-20261219-ATS-030-handoff.md
    reason: Integration scope and inputs
  - path: ../user/REQ-20261219-ATS-011.md
    reason: Approved local review
---

# Evidence Pack · WI-20261219-ATS-030

## Summary

2026-12-19 KST · docops · Windows local `main 2076274` plus working changes. Integrated the final user decisions, source findings and acceptance proposals across the purchase, licensed use, refund and notice paths.

## Scope / DoD Check

- [x] Reconcile WI027–029 with the final clarification, isolate the B2 and candidate restrictions and identify proposed controls.
- [x] Provide the first implementation unit, business decisions, recovery rules and prospective tests.
- [x] Limit changes to the [Korean decision brief](../user/WI-20261219-ATS-030-summary.md) and this evidence pack. The handoff lists no successor.

## Reference Documents (Tier 0–2)

Injected through the [handoff](WI-20261219-ATS-030-handoff.md) under [REQ011](../user/REQ-20261219-ATS-011.md). Role `docops`, documentation integration, required tiers [0, 1] per `.claude/config/context-injection-rules.json:59,204–210`.

| Tier | Inputs and use |
|---|---|
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` for scope, service responsibilities, traceability and terminology |
| 1 | `docs/policies/{security-policy,quality-gates}.md` for private inputs and validation limits |
| 2 | `docs/index.md`, `docs/design/`, `docs/ui/atstudio-front-list.md`, `frontend/src`, `src/main`, `scripts/deployment` for source and candidate boundaries |
| 2 | REQ-20261104-ATS-002, [December 1 decisions and completion](../user/REQ-20261201-ATS-004.md), REQ-20261212-ATS-001/002, [December 12 review](../user/WI-20261212-ATS-007-summary.md), private HWP extracts identified in the handoff, REQ-20261213-ATS-019, [WI130 addendum · public summary](../../docs/registry/git-checkpoint-20261223.md#december-13-b2-restrictions) for policy precedence and the file hold |
| 2 | December 19 WI017–020 and WI024–026 summaries and evidence, WI027–029 summaries and evidence for scope, current gaps, prior tests and proposals. MA supplied the final clarifications and the public cross-checks linked beside each claim in the brief. |

## Evidence Pointers

Java service paths start at `src/main/java/com/atstudio/atstudio/service/`. T and P below refer to the terms and privacy documents. Paragraph numbers use the HWP identifiers, independent of text-file line numbers.

| Decision or risk | Reproduction pointer |
|---|---|
| The final clarification governs normal expiry, BUSINESS STANDARD, grace and full reversal. Only an original placement lawfully produced **and** first published in the valid paid period survives ordinary expiry. | T2(10–11), T10(4–9), T16, T21(9), checkout P298. [WI027](WI-20261219-ATS-027-evidence-pack.md) reconciles SR-78, the September grace tests and November repeat-access correction. `DownloadService.java:48–114`, `LicenseService.java:36–61`, `UserService.java:179–244`, `AdminWhitelistChannelService.java:149–224` expose distinct decisions for file, proof, account and external status. |
| Checkout text exists without individual server evidence. Billing and refund dates can differ from the dates displayed. | T9–10, T20, T20-2, T21, P3, P5, P9. [WI028](WI-20261219-ATS-028-evidence-pack.md) and `frontend/src/pages/subscriber/SubscriptionPaymentPage.tsx:40–46`, `../dto/payment/BillingAgreementPrepareRequest.java:9–18`, `../dto/payment/BillingAgreementConfirmRequest.java:8–13`, `BillingAgreementPrepareTransactionService.java:111–158,251–275`, `PaymentCommandTransactionService.java:266–295,519–550,598–638,749–763,1102–1139`. |
| A matched order and nonempty last transaction key can pass without checking the specific cancellation. The access correction is independent. | `payment/provider/recurring/TossBillingProvider.java:449–483,524–563`, `PaymentRefundTransactionService.java:68–110,125–159,179–222`, `AdminPaymentEntitlementCorrectionService.java:178–260`. Compare the [provider response fields](https://docs.tosspayments.com/reference) identified by MA on December 19. |
| D−3 lacks cancellation instructions, cancellation copy promises downloads, price rejection copy can imply billing. | T3, T20-2, T26, P17. [WI029](WI-20261219-ATS-029-evidence-pack.md), `BillingNotices.java:34–39,61–86,104–118`, `PricingConsentService.java:82–91,188–201`, `mail/BillingMailOutbox.java:25–103`, `campaign/CampaignAudience.java:16–113`. The [December 2 receipt](WI-20261201-ATS-009-evidence-pack.md) covers an isolated TEST order and one designated inbox. |
| No transition of trial identities or rights. The earlier download test predates the hold. | [WI019](WI-20261219-ATS-019-evidence-pack.md), [WI020](WI-20261219-ATS-020-evidence-pack.md), [WI024 app](WI-20261219-ATS-024-evidence-pack.md), [WI025 UI](WI-20261219-ATS-025-evidence-pack.md), [WI026 proxy](WI-20261219-ATS-026-evidence-pack.md). Prior local candidate checks include synthetic member, admin and repeat denials, desktop and mobile-width UI and static proxy coverage. |

## Proposed implementation order and state transitions

These are logical records and expected outcomes for a subsequent implementation. Names below convey the intended identity and state. No schema, worker or feature switch changed.

1. **Order proof first.** With outbound effects disabled, prepare an owner-bound offer revision for each member class, tier and cycle. Store the immutable offer, use scope, limits, applicable terms, rendered checkout texts P297–301, price revision, annual total, regular month, currency, current amount, next amount and date, cancellation instructions and quote expiry. Preserve the exact five strings. Under `(orderId, quoteRevision, itemId)` bind each choice and server time before authorization. Record explicit recurring assent separately under T20-2. Never infer it from acknowledging the conditions or impose a universal sixth statutory checkbox. Keep signup collection, the public privacy notice, marketing and later price-change choices distinct. Validate the same owner, business approval, purpose, unexpired quote, revisions and required choices again on return. Stale input requires fresh confirmation before submission. Never persist callback secrets in this proof.
2. **Order and term.** Use `(agreementId, periodId)` to serialize due selection, cancellation, price withdrawal, refund hold, expiry and recovery. Key submitted attempts by order and sequence. Prepared → consent captured → submitted → confirmed, definite decline or unknown. A delayed response must match the original owner, order, amount, transaction and purpose before posting once. Store approval instant and offset, finalization, supply, document receipt, coverage interval, charge date and retry deadline separately. Use Seoul dates consistently. Select exactly one tier at the shared boundary. Resolve the overlap policy before changing inclusive end dates that also drive D−3 and renewal queries. A registration-only result creates no payment or license.
3. **Renewal.** Active → renewal disabled on actual cancellation, leaving paid access through the term. A definite automatic decline enters recovery through D+3 inclusive with at most three total attempts including the first. Exhaustion suspends billing even if service access remains. Do not infer new publication rights during grace. Recheck current consent for the specific revision immediately before each submission, including retries. Restore once on confirmed recovery. Never convert uncertainty into a decline. Keep the ability to cancel future billing during reconciliation.
4. **Rights.** Preserve the member and Track UUID, attach `(licenseId, periodId, amendmentId, recordingRevision)` to the purchase proof and capture title, ISRC, actual scope and issue time. Keep the original and append corrections. Distinguish eligibility, first grant, transfer start, interruption and completion. Retain the correct use evidence without unnecessary publication data. At ordinary expiry block new use and repeat download immediately, preserve qualifying placements and allow private review. An export, partner submission, registration, removal and case result each need their own timestamp. Use a private claim ID linked to proof, coverage and first publication, with a three-business-day review clock from complete evidence. Track external response separately.
5. **Refund.** Separate statutory withdrawal eligibility, nonconformity, ordinary annual termination, monthly review, duplicate billing and upgrade adjustment. Key by case, original payment and approved allocation. Review → approved → executing → confirmed, rejected or pending reconciliation. Lock and reserve each original order balance. Deduct prior confirmed payments for the same award once. Use integral KRW and skip zero provider requests. Require the matched payment and unique cancellation `transactionKey`, `cancelStatus=DONE`, `cancelAmount` and reconciled `balanceAmount`. Do not choose by array order or latest transaction alone. Once confirmed, queue the financial notice and link a separately approved correction to the affected period and grants. Partial refunds require a manual disposition and effective date. A confirmed full T21(9) reversal ends only that license, blocks further grants from it even while correction is pending and triggers the specified file and publication remedies. Preserve legitimate purchases on duplicate-charge returns.
6. **Delivery and withdrawal.** Within the business transaction, reserve `(recipientId, kind, sourceEventId)`. Use one ordinary reminder per agreement and due period, one acknowledgement per real cancellation transition, separate refund and correction IDs and distinct price decisions. Refresh mutable instructions before dispatch, correct a delivered notice through the change event and suppress stale retries. Separate queued, claimed, accepted by transport, received, bounced and unknown. Preserve historical receipts as of their event. Reconcile late entrants and former holders for required notices. Before account erasure stop future billing and marketing, resolve pending transactions, offer proof export, separate purpose-limited records by trigger and expiry, and record external removal. Reapply later erasure records before restored access. Never infer ownership from a reused email.

## Commands and outputs

- Bounded PowerShell `Get-Content -Encoding utf8` and `Select-String` against the handoff, decisions, dependency summaries, evidence and cited source. Match the HWP paragraph marker P297–301, strip the paragraph label and checkbox, and compare with the five literal strings at UI lines 41–45. All five matched exactly. Private extracts contained 302 and 323 paragraphs. MA verified their correspondence to the supplied originals.
- MA independently evaluated the six `src/main/resources/seed.sql:17–22` rows for 0–12 completed months and separate used extras of zero, 5,000 or the annual amount. All 234 outcomes of `max(0, paid − regularMonthly × completedMonths − usedExtras)` were in [0, paid]. All six three-month values matched WI028. BUSINESS PREMIUM yielded 699,300 KRW, superseding the draft's 749,250 example. MA also checked WI028's four month-end dates, leap-year, delayed approval, prior award and upgrade rounding examples by separate arithmetic. These samples establish neither live prices nor the final anniversary policy.
- Public statute and API comparisons are attributed to MA in the brief, with the links adjacent to the findings. No separate network access, application build, runtime, DB, provider or delivery test in WI030. No legal opinion or release approval.
- PowerShell `Test-Path -LiteralPath` resolved all 26 local Markdown links across the two outputs. Row delimiter counts were consistent across 36 table rows. No trailing whitespace was found.

## Prospective acceptance tests

| Synthetic scenario | Required invariant |
|---|---|
| Two buyers, administrator, 12 offers, mismatched owner, changed quote, missing choice, callback replay and 0 KRW registration | At most one matching financial effect and one purchase proof per confirmed order. Reject missing consent before charge. No cross-account lookup or trial inheritance. Test own company video, client delivery and ad separately. |
| Month-end and leap day, delayed approval, simultaneous upgrade and expiry, D−3 replay, D−2 choice, cancellation and reinstatement, D+3 and D+4 | One applicable tier, no stale price or duplicate reminder, one acknowledgement per transition, no fourth attempt and no unknown resubmission. Compare API, UI, receipt, proof and mail. |
| Held original, direct and range requests, first and repeated transfer, resubscription, interrupted delivery and recording replacement | During the hold no original, new license or counter effect. Verify seeking separately. In a later authorized simulation, retry and resubscription preserve the UUID and quota. Only the qualifying prior placement survives expiry. |
| Missing written notice, later supply, incomplete transfer, separable unsupplied item, exception, annual zero, partial then full, duplicate billing, mismatched cancel and interrupted correction | Review eligibility before calculation. Zero provider calls for zero award. No double deduction, duplicate money, unrelated revocation or premature completion message. Receipt, ledger, settlement, rights and two event histories reconcile. |
| Lost transport response, policy deadline, withdrawn marketing choice, rights defect, external delay, deleted owner, reused email and restored queue | Suppress stale instructions and advertising, preserve an approved private reply path, record the actual outcome separately from submission, and exclude expired identities, trial jobs and earlier erasures on restore. |

## Risks / Rollback

The open business choices and public disclosure checks are grouped in the brief. During a future rollout, stop affected new submissions if prices, rights, recipients, provider evidence or trial separation diverge. Preserve existing lawful access and evidence. Reconcile ambiguous financial and mail submissions against their original IDs before considering a safe retry. A lease timeout cannot establish failure. Repair a failed local correction without repeating the refund. Keep the file hold and use only a compatible, tested prior release after checking outstanding records and erasures. For this documentation-only WI, supersede the two linked deliverables and retain historical sources.
