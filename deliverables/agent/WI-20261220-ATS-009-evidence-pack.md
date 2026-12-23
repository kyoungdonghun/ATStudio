---
version: 1.0
last_updated: 2026-12-20
project: PRJ-ATS-001
owner: cr
category: evidence-pack
status: stable
related_wi: WI-20261220-ATS-009
---

# Evidence Pack: WI-20261220-ATS-009

## Summary

On 2026-12-20 KST, cr reviewed the local checkout journey on Windows, main 2076274 plus the existing working tree. The UI now verifies both membership reads before reporting success and stops payment requests when another browser tab replaces the login.

## Scope / DoD Check

- [x] Compare the Java DTOs and consent controller to the Axios fixtures in WI006.
- [x] Reproduce inconsistent outcomes, nonzero card registration and stale-session behavior. Retest the corrections and read-only recovery.
- [x] Preserve B2 download holds, candidate route and API holds, normal token rotation and explicit authorization during login.

## Reference Documents (Tier 0-2)

The [handoff](WI-20261220-ATS-009-handoff.md) supplies the following pointers under the cr rules in `.claude/config/context-injection-rules.json`.

| Tier | Injected references | Purpose |
| --- | --- | --- |
| 0 | `docs/standards/` core-principles, development-standards, documentation-standards, glossary and evidence-pack-standard | Engineering and evidence |
| 1 | `docs/policies/` security-policy, quality-gates and access-control-policy | Session boundaries and review |
| 2 | `docs/index.md`, `docs/templates/eval-report-template.md`, `docs/design/api-spec.md`, `docs/ui/`, `docs/standards/frontend-standards.md`, `.agents/skills/react-best-practices/AGENTS.md` | Checkout and frontend conventions |
| 2 | [Approved request](../user/REQ-20261220-ATS-003.md), WI-20261220-ATS-003 through [006](WI-20261220-ATS-006-evidence-pack.md), WI-20261219-ATS-030 and 040–045, [terms](../user/WI-20261219-ATS-043-summary.md) | Prior evidence and boundaries |

## Evidence Pointers

Java source references are relative to `src/main/java/com/atstudio/atstudio/`. The equivalent candidate sources are under `src/salesCandidate/java/`.

- `dto/payment/BillingAgreementPrepareResponse.java`, `PurchaseQuote.java`, candidate `controller/PurchaseConsentController.java` and `service/SalesOrderEvidence.java` define the five confirmations, separate renewal consent, quote ID and next charge. The prepared amount for card registration is zero in `service/BillingAgreementPrepareTransactionService.java`.
- `dto/payment/PaymentCommandOutcomeResponse.java` identifies the user subscription and target. The two current membership reads each contain `dto/subscription/UserSubscriptionResponse.java` with user ID, status, cycle and nested plan type. See `service/BillingAgreementApplicationService.java` and `service/UserSubscriptionService.java`.
- `frontend/src/pages/subscriber/SubscriptionPaymentPage.tsx` checks both records against the member, account type, provider, subscription status, plan and cycle. The returned order must also match the prepared plan and cycle when the one-use record is available. `frontend/src/utils/purchaseReturn.ts` stores those two fields with the existing tab-bound quote, without provider credentials. An old or unavailable quote cannot trigger a quoted confirmation. A user can check an owned order again without submitting another payment. Nonzero card-only callbacks stop before confirmation.
- `frontend/src/api/client.ts` checks token ownership before payment and subscription requests, on delayed success and failure, before refreshing, and before applying refreshed tokens. A response from a replaced session cannot clear the newer login. The same-session refresh path remains covered.
- Regression files under `frontend/src/` are `api/client.test.ts`, `test/salesQuoteJourney.integration.test.tsx`, `test/b2CheckoutPlayer.integration.test.tsx` and `pages/subscriber/{SubscriptionPaymentPage,SubscriptionPaymentReplay,SubscriptionSession}.test.tsx`.

## Commands & Outputs

From `frontend/` using only the local toolchain:

```powershell
.\node_modules\.bin\vitest.cmd run src/api/client.test.ts src/api/domainApis.test.ts salesQuoteJourney SubscriptionPaymentPage SubscriptionPaymentReplay SubscriptionSession b2CheckoutPlayer salesCandidate.test --maxWorkers=2 --no-color
.\node_modules\.bin\tsc.cmd -b --noEmit
```

Run `eslint.cmd --max-warnings 0` and `prettier.cmd --check` in the same local bin directory on the nine TypeScript files listed above.

## Tests

- Before the checkout fix, 8 of 11 selected cases failed. Seven different ownership, status, plan or cycle mismatches allowed completion. One nonzero registration callback attempted confirmation.
- Before the refresh fix three tests failed. A replacement login could be used for replay, overwritten on refresh success or cleared on failure. Five first-dispatch checks and two delayed response checks also failed before extending ownership checks to those paths.
- At 00:34:08 KST the final targeted run passed 282/282 across eight files. TypeScript, ESLint and Prettier passed. The coordinator separately reported 937 passing tests across 35 files, 20-file lint and formatting, type checking and candidate build `index-Bg57auAJ.js`. The test counts overlap.

## Risks / Rollback

These are synthetic local checks with a memory router, Axios adapter and SDK stub. They do not demonstrate real payment, an actual duplicate charge or operational exposure. The candidate checkout stays blocked. When browser storage is lost, recovery depends on the authenticated server order and membership reads. No server, live data, backup, external provider or Git history changed. Revert only this WI's hunks in the nine files together, preserving older work. No successor is listed.
