# Evidence Pack: WI-20261219-ATS-036

## Summary

Independent checkout, consent and license review by qa-fe on 2026-12-19 KST, local Windows main 2076274 plus existing working changes.

## Scope / DoD Check

- [x] Compared the catalog and accepted offer, preserved monthly list price and tested five individual confirmations plus separate renewal acceptance.
- [x] Bound the quoted callback to its owner, order, amount and quote. Verified the UI, Axios payloads and SDK invocation count using synthetic responses.
- [x] Tested historical proof with owner changes, invalid records, legacy absence and a resubscription gap. Preserved B2 and candidate restrictions.

## Reference Documents (Tier 0-2)

[Handoff](WI-20261219-ATS-036-handoff.md) for [REQ-013](../user/REQ-20261219-ATS-013.md). Coordinator injection for qa-fe per .claude/config/context-injection-rules.json.

| Tier | Inputs |
| --- | --- |
| 0 | docs/standards/core-principles.md, development-standards.md, documentation-standards.md, glossary.md |
| 1 | docs/policies/security-policy.md and docs/index.md |
| 2 | WI027–033 and [WI030 decisions](../user/WI-20261219-ATS-030-summary.md), docs/design, docs/ui, frontend and Java contracts. Coordinated with WI034 for PurchaseQuote and BillingAgreementConfirmRequest, WI035 for LicenseResponse. |

## Evidence Pointers

Under frontend/src, the 12 reviewed and changed files are grouped below.

- api/payments.ts, utils/purchaseReturn.ts and hooks/useAccountStorageCurrent.ts add the quoted plan fields, callback quoteId, KST expiry checks and storage ownership checks.
- pages/subscriber/SubscriptionPaymentPage.tsx around ownsCheckout, handleRedirect, handleConfirm and matchesPurchaseQuote. The quote must match the active plan, member type, limits and monthly price. An exact same-origin callback path is required for a quoted purchase. Provider keys stay out of the temporary record. The quote ID stays out of the URL.
- pages/subscriber/LicenseDetailPage.tsx around validHistory and the historical section. Show the original recorded time, type and terms independently from current metadata. Reject inconsistent evidence without reconstructing missing periods.
- pages/public/SubscriptionPlanPage.tsx and SubscriptionPlanPage.test.tsx cover normal expiry, business STANDARD restrictions and certification in the default FAQ. The B2 and preview FAQ branches are separate.
- pages/subscriber/SubscriptionPaymentPage.test.tsx, SubscriptionPaymentReplay.test.tsx, SubscriptionSession.test.tsx and LicenseDetailPage.test.tsx cover the new boundaries. test/salesCandidate.test.tsx exercises blocked prepare, consent and confirm before adapter dispatch.

## Commands & Outputs

From frontend with npm_config_offline=true and existing dependencies.

```powershell
npm run test -- SubscriptionPaymentPage SubscriptionPaymentReplay SubscriptionSession SubscriptionPlanPage LicenseDetailPage domainApis salesCandidate b2CheckoutPlayer checkoutPrepareAttempt adminSubscriberPages.coverage pilotPersonalPages
npm run typecheck
.\node_modules\.bin\eslint.cmd --max-warnings 0 @paths
.\node_modules\.bin\prettier.cmd --check @paths
```

Use the 12 relative paths above prefixed with src/ for the PowerShell paths array. All 320 tests across 12 files passed at 22:31 KST. TypeScript, ESLint and Prettier passed. Compared all seven confirmation, renewal and cancellation literals against SalesOrderEvidence.java, including the order of the first five.

## Tests

- Before fixes the targeted run reported 36 failures. Six reflected an imprecise text lookup in the test. Restoring the original toast assertion yielded six passes and five genuine offer mismatches in that group. Other failing cases included consent after expiry or tab replacement, provider launch after expiry during assent, missing quote binding, stale historical information and contradictory FAQ text.
- During correction, the new annual business STANDARD test with the actual Axios client and a synthetic adapter reproduced two SDK launches when clicking again after SDK resolution. Keeping the order locked pending navigation produced one prepare, one consent, one SDK launch and one matching confirm. Replaying the callback did not send another confirm. Initial TypeScript teardown return and formatting issues were corrected.
- Negative cases include stale plan or limits, foreign callback, expiry, swapped order or account, altered amount, duplicate or stripped purchase marker, lost tab context, cancellation, malformed proof, wrong owner and B2 paid quote. Positive cases include unchanged TEST re-registration, rotation, different next price and separate June and August periods.

## Risks / Rollback

One latest quoted launch per tab uses sessionStorage for owner ID, order ID, amount, expiry and quote ID. Returning in a different tab, losing storage or a client clock ahead of the server may prevent confirmation. The backend remains responsible for rejecting missing or mismatched quotes, including callbacks that lose both the marker and browser state. Legacy unquoted TEST and card-only requests retain their prior contract. No real provider, mail, data, deployment, backup, audio transfer or browser acceptance was exercised. Keep payment and original-file holds in place. Roll back only these frontend hunks together with the paired WI034 contract in an isolated copy. Preserve prior work and all existing evidence.
