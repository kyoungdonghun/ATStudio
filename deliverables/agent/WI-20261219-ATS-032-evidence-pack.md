# Evidence Pack: WI-20261219-ATS-032

## Summary
Local checkout acceptance and historical owner display on main 2076274 plus existing tree, 2026-12-19 KST.

## Scope / DoD Check
- Optional quote for legacy TEST, mandatory for LIVE initial purchase, forbidden for card-only replacement and B2. Server schedule may set a different next amount. Five labels plus independent renewal acceptance. An acknowledgment must match before SDK loading.
- Owner and route checks on license details. No period projection for pilot/B2, no synthetic reconstruction of legacy data.

## Reference Documents (Tier 0-2)
[Packet](WI-20261219-ATS-032-handoff.md), [REQ](../user/REQ-20261219-ATS-012.md), [design](../user/WI-20261219-ATS-030-summary.md).

## Evidence Pointers
Under frontend/src: api/payments.ts, api/licenses.ts, api/domainApis.test.ts, utils/purchaseTerms.ts, pages/subscriber/{LicenseDetailPage,SubscriptionPaymentPage}.{tsx,module.css,test.tsx}. Compared seven strings with SalesOrderEvidence.java and checked the first five in sequence. Checked PurchaseConsentController and LicenseResponse DTO shapes.

## Commands & Outputs
From frontend, npm run typecheck passed. Local Prettier --check on ten paths and ESLint --max-warnings 0 on eight TS/TSX paths passed.

## Tests
npm run test -- SubscriptionPaymentPage SubscriptionPaymentReplay LicenseDetailPage domainApis salesCandidate b2CheckoutPlayer
7 suites, 205 tests passed. Includes simulated SDK, mismatch, failed acknowledgment, changed session, malformed/absent LIVE quote, scheduled price difference, authorization ordering, wrong owner and pilot regression.

## Risks / Rollback
No external requests or credentials. Mocked page and API tests do not establish runtime availability. Sales-candidate routing remains closed. Keep checkout closed if reverting all ten frontend changes together with matching backend contract. Do not erase acceptance records.
