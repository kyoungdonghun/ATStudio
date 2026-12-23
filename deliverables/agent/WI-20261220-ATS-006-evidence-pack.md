# Evidence Pack: WI-20261220-ATS-006

## Summary

On 2026-12-20 at 00:20 KST qa-fe verified two local component journeys on Windows, main 2076274 plus the existing worktree.

## Scope / DoD Check

- [x] Preserve the packaged checkout hold. Use an isolated component mount with full mode, original downloads held, synthetic Axios adapter and stubbed SDK.
- [x] Observe request serialization through the actual client and reconciliation against two distinct read models.

## Reference Documents (Tier 0-2)

[Handoff and tier pointers](WI-20261220-ATS-006-handoff.md), [approved scope](../user/REQ-20261220-ATS-002.md), WI001-003, project frontend and quality standards.

## Evidence Pointers

Under frontend/src, test/salesQuoteJourney.integration.test.tsx exercises pages/subscriber/SubscriptionPaymentPage.tsx via api/payments.ts, api/client.ts, auth store, MemoryRouter, session storage and an in-memory adapter. The quote uses candidate-rights-20261219. The payload matches PurchaseConsentController.Request. Both billing cycles require six checks, a prepare key and one consent. Returning with an agreement for a different subscription id holds completion despite DONE. A status recheck with matching records reaches a management route sentinel. No repeated POST, consent, confirmation or SDK handoff occurred.

## Commands & Outputs

From frontend, run node_modules/.bin/vitest.cmd run salesQuoteJourney salesCandidate.test SubscriptionPaymentPage SubscriptionPaymentReplay b2CheckoutPlayer --maxWorkers=2. Run node_modules/.bin/eslint.cmd --max-warnings 0 and node_modules/.bin/prettier.cmd --check against src/test/salesQuoteJourney.integration.test.tsx.

## Tests

Focused 2/2, expanded 197/197 in five files including the focused cases, lint and formatting passed.

## Risks / Rollback

No server or real provider is connected in these UI tests. No operational, backup or product changes. Withdraw only the new test to revert this coverage.
