# Evidence Pack · WI-20261220-ATS-082

## Summary

The isolated stage 16 storefront used the new-order price predicate for paid member views. It now separates the current catalog from an existing period reported by the server.

## Scope / DoD Check

- [x] Keep the buyer identity, active period, owner and plan checks.
- [x] Hold new orders on changed prices or price versions and leave the legacy storefront unchanged.
- [x] Run local storefront, purchase return and subscriber regressions. WI-083 owns integrated browser evidence.

## Reference Documents

[Handoff](WI-20261220-ATS-082-handoff.md) and [REQ-025](../user/REQ-20261220-ATS-025.md) supply Tier 0 core, development, documentation, glossary and frontend standards, Tier 1 quality, security, access and versioning, and Tier 2 decision index, evaluation template and React guidance for qa-fe. [Prior review](WI-20261220-ATS-077-evidence-pack.md) documents the original limitation.

## Evidence Pointers

- [Storefront guards](../../frontend/src/config/storefront.ts) separate isExistingPlan and isLocalPlan. Existing members may have positive integral won amounts within the database column range and positive version IDs. A current catalog alone cannot prove payment. Only the server can authorize downloads.
- [Plan cards](../../frontend/src/pages/public/SubscriptionPlanPage.tsx) explain displayed prices and mark the subscribed plan. The profile, player, management and payment-return views share isLocalSubscription.
- [Access tests](../../frontend/src/salesRelease/storefrontAccess.test.tsx) include changed monthly, yearly and both prices, version-only changes, bad limits, wrong owners, expiry and callback recovery. The previous fixed-price negative examples of 1 monthly and 9,900 yearly are valid catalog amounts in this test. They now exercise existing access and checkout refusal. Zero, fractions, invalid versions and out-of-range amounts remain rejected.

## Commands and outcomes

Windows, 2026-12-20 KST, main 2076274 plus working changes, from frontend with local binaries.

~~~
vitest run vite.config.test.ts src/salesRelease src/pages/admin/AnnualRefundPreview.test.tsx src/pages/admin/PaymentOperationsPage.test.tsx src/pages/public/SubscriptionPlanPage.test.tsx src/pages/subscriber/SubscriptionPaymentPage.test.tsx src/pages/subscriber/SubscriptionPaymentReplay.test.tsx src/pages/subscriber/SubscriptionSession.test.tsx src/pages/subscriber/ProfilePage.test.tsx src/pages/subscriber/SubscriptionManagePage.test.tsx src/utils/loginReturn.test.ts src/api/adminContracts.test.ts --maxWorkers=3
tsc -b
eslint src/config/storefront.ts src/pages/public/SubscriptionPlanPage.tsx src/salesRelease/storefrontAccess.test.tsx
prettier --check src/config/storefront.ts src/pages/public/SubscriptionPlanPage.tsx src/salesRelease/storefrontAccess.test.tsx
$env:ATS_SALES_RELEASE_ID='ats-local-16-20261220'
vite build --mode sales-storefront
~~~

The initial storefront run passed 39 tests. Prettier flagged two changed files, corrected in the affected blocks. The first wider run passed 680 checks. The final suite with price-version tests passed all 683 checks across 17 files. TypeScript, ESLint, formatting and Vite passed. SHA-256 of index.html was ef86b9ce52fc2ebb1fa9d85d61caf8518c94f43fac81ed90cb7c77c95243f5ea and assets/main-Cyr2lkXb.js was 361be56a75040b44f0429bd957f92b74da27d9426a291b1104446f690fe7445f.

## Risks and rollback

Local synthetic checks only. No real reprice, renewal, payment, remote service or backup work. Keep the release on hold pending independent review. To roll back, revert the three scoped changes above and rebuild the previous matching local bundle.
