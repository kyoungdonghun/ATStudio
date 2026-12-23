# Evidence Pack · WI-20261220-ATS-085

## Summary

The local stage 16 storefront rejected a paid period after auto-renewal cancellation. The reviewed check accepts a remaining paid period with matching owner, calendar, plan and valid catalog. A new checkout confirmation still requires ACTIVE.

## Scope / DoD Check

- [x] Review [082](WI-20261220-ATS-082-evidence-pack.md) and [083](WI-20261220-ATS-083-evidence-pack.md) for existing subscribers and price-version changes.
- [x] Reproduce the monthly and annual regression, fix the display and keep the order boundary.
- [x] Run the focused release suite and rebuild the isolated storefront. Keep release on hold.

## Reference Documents

The qa-fe [handoff](WI-20261220-ATS-085-handoff.md) and [REQ](../user/REQ-20261220-ATS-026.md) supply the following pointers.

- Tier 0: docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md, docs/standards/frontend-standards.md
- Tier 1: docs/policies/quality-gates.md, docs/policies/security-policy.md, docs/policies/access-control-policy.md, docs/policies/versioning-policy.md
- Tier 2: docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md

## Evidence Pointers

- [Storefront predicate](../../frontend/src/config/storefront.ts) permits CANCELLED through the original final Seoul calendar day in the monthly and annual stage 16 fixture. The same check serves [PlayerBar](../../frontend/src/layouts/PlayerBar.tsx) and [Profile](../../frontend/src/pages/subscriber/ProfilePage.tsx). File access remains a server decision.
- [Plan banner](../../frontend/src/pages/public/SubscriptionPlanPage.tsx) and [subscription management](../../frontend/src/pages/subscriber/SubscriptionManagePage.tsx) display the cancellation and expiry information without changing the existing order form.
- [Payment return](../../frontend/src/pages/subscriber/SubscriptionPaymentPage.tsx) requires an active subscription before confirming checkout. The existing checks still hold new purchases for changed prices and effective versions.
- [Storefront cases](../../frontend/src/salesRelease/storefrontAccess.test.tsx) replace the invalid CANCELLED rejection example with EXPIRED, cover cancellation through the final second in both cycles, reject the following day and keep the confirmation screen unresolved for a cancelled period.

## Commands and outputs

Windows, 2026-12-20 KST, main 2076274 plus working files. From frontend with local binaries.

~~~
vitest run src/salesRelease/storefrontAccess.test.tsx --maxWorkers=2
vitest run vite.config.test.ts src/salesRelease src/pages/admin/AnnualRefundPreview.test.tsx src/pages/admin/PaymentOperationsPage.test.tsx src/pages/public/SubscriptionPlanPage.test.tsx src/pages/subscriber/SubscriptionPaymentPage.test.tsx src/pages/subscriber/SubscriptionPaymentReplay.test.tsx src/pages/subscriber/SubscriptionSession.test.tsx src/pages/subscriber/ProfilePage.test.tsx src/pages/subscriber/SubscriptionManagePage.test.tsx src/utils/loginReturn.test.ts src/api/adminContracts.test.ts --maxWorkers=3
tsc -b
eslint src/config/storefront.ts src/pages/public/SubscriptionPlanPage.tsx src/pages/subscriber/SubscriptionManagePage.tsx src/pages/subscriber/SubscriptionPaymentPage.tsx src/salesRelease/storefrontAccess.test.tsx
prettier --check src/config/storefront.ts src/pages/public/SubscriptionPlanPage.tsx src/pages/subscriber/SubscriptionManagePage.tsx src/pages/subscriber/SubscriptionPaymentPage.tsx src/salesRelease/storefrontAccess.test.tsx
$env:ATS_SALES_RELEASE_ID='ats-local-16-20261220'
vite build --mode sales-storefront
~~~

## Tests

The two new paid-period checks initially failed on the access predicate. The other 48 passed. The focused rerun passed all 50, followed by 686 passes across 17 files including those 50. TypeScript, ESLint, Prettier and Vite passed. The index SHA-256 was d26814b7ca94cfca1ca5b674c859b6aa227822692c6ef9d15070738a98a0e9f7 and assets/main-B9d54uOA.js was 91b5ff60505b4e19a6f83c8e8baa500078ea8b5734ef1eabd5ea8d9972074c1e.

## Risks / Rollback

UI checks use synthetic responses and fixed clock instants. They cover re-evaluation at the date boundary. Actual checkout, cancellation, renewal, mail delivery and file authorization are outside this UI suite. [087](WI-20261220-ATS-087-handoff.md) consolidates the local runtime evidence. To reverse the UI change, revert only these five scoped edits and rebuild the paired local output. No deployment or backup changes.
