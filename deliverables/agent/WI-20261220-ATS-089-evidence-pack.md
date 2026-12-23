# Evidence Pack · WI-20261220-ATS-089

## Summary

The isolated stage 18 storefront reuses the member pricing panel on the active subscription page. Acceptance, refusal and withdrawal require an explicit click. The page checks the returned decision against a fresh read before reporting it.

## Scope / DoD Check

- [x] Bind the new storefront identity and route set only on ats-local-18-20261220.
- [x] Show the price pair, date, billing cycle, simulated charge boundary and stored choice. Only the local verified buyer with a current active period sees the new controls.
- [x] Check old release behavior, session changes, duplicate submission, malformed terms and a stale readback. Keep the live release on hold.

## Reference Documents

[REQ-027](../user/REQ-20261220-ATS-027.md) and [handoff](WI-20261220-ATS-089-handoff.md) supply Tier 0 core, development, documentation, glossary and frontend standards, Tier 1 quality, security and access policies, and Tier 2 decision and React guidance. Role qa-fe, based on .claude/config/context-injection-rules.json.

## Evidence Pointers

- [Vite](../../frontend/vite.config.ts), [storefront](../../frontend/src/config/storefront.ts), [entry](../../frontend/src/salesRelease/storefrontEntry.ts), [journey](../../frontend/src/salesRelease/journey.ts) and [auth](../../frontend/src/api/auth.ts) select the pricing manifest and pin the release in startup and policy responses.
- [Client](../../frontend/src/api/client.ts) limits decision writes to the buyer and [pricing API](../../frontend/src/api/pricingConsent.ts) supports cancellation and disables automatic replay for the new decision request.
- [Management page](../../frontend/src/pages/subscriber/SubscriptionManagePage.tsx) and [pricing panel](../../frontend/src/pages/subscriber/PricingConsentPanel.tsx) check membership, session, offer identity and the persisted result. An ambiguous outcome clears the choices and asks for a refresh.
- [New tests](../../frontend/src/salesRelease/pricingMember.test.tsx) use synthetic responses and an isolated login.

## Commands and tests

Windows local 2026-12-20 KST, main 2076274 with working files. From frontend with node_modules/.bin:

~~~powershell
vitest run vite.config.test.ts src/salesRelease src/pages/admin/AnnualRefundPreview.test.tsx src/pages/admin/PaymentOperationsPage.test.tsx src/pages/public/SubscriptionPlanPage.test.tsx src/pages/subscriber/SubscriptionPaymentPage.test.tsx src/pages/subscriber/SubscriptionPaymentReplay.test.tsx src/pages/subscriber/SubscriptionSession.test.tsx src/pages/subscriber/ProfilePage.test.tsx src/pages/subscriber/SubscriptionManagePage.test.tsx src/utils/loginReturn.test.ts src/api/adminContracts.test.ts --maxWorkers=3 src/test/pricingConsent.test.tsx src/pages/subscriber/SalesMemberNotice.test.tsx
tsc -b
eslint <ten changed web files above>
prettier --check <ten changed web files above>
$env:ATS_SALES_RELEASE_ID='ats-local-18-20261220'
vite build --mode sales-storefront
~~~

Focused tests passed 15/15. The wider suite including these passed 701 checks across 20 files. TypeScript, ESLint, formatting and Vite all passed. The resulting index.html SHA-256 was c213cc1e31cff1a0d4f38468bc57198e6c54027b3e2d2456d6d1744b73135237.

## Risks and rollback

No external effects, production, backup, provider or scheduler work. Browser and database runtime verification belongs to [091](WI-20261220-ATS-091-handoff.md). The server enforces the actual decision window and eligibility. Rebuild the prior paired release to return to the previous isolated test mode.
