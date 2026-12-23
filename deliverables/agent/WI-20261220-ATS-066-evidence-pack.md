# WI-20261220-ATS-066 – Existing sales screens on loopback

## Summary and scope

Owner web15 (se), 2026-12-20 KST, Windows, main 2076274 plus working files. Local frontend gate passed. See [REQ](../user/REQ-20261220-ATS-021.md) and [handoff](WI-20261220-ATS-066-handoff.md) for the Tier 0 standards, Tier 1 policies, Tier 2 references and dependency on 065. Report to 069. The separate browser run belongs to 068.

## Evidence pointers

- `frontend/vite.config.ts`, `sales-storefront/index.html`, `src/config/storefront.ts` and `src/salesRelease/storefrontEntry.ts` select a separate output, a loopback origin on port 18084, release 15 on the relay and the existing 14r journey capability contract. The dedicated build substitutes localBilling for the provider SDK. No provider script URL matched the output scan.
- `src/api/{client,auth}.ts`, app mode and router changes retain the integrated restrictions outside this build. Existing layouts, signup, email verification, plan, checkout, subscription, track and notice components handle the synthetic user, explicit verification after URL clearing, monthly individual Standard plan, five purchase confirmations and renewal consent, local callback, read-only subscription status and access to the existing download, history, license and admin views.
- `src/salesRelease/storefrontOrder.ts` verifies the quote and current and next KRW 9,900 amounts. Only the two exact default local callback paths at localhost port 5173 map to the relay. Reject a different origin, path, query, missing quote or changed synthetic billing settings.

## Commands and results

From frontend with installed local binaries:

```powershell
$env:ATS_SALES_RELEASE_ID='ats-local-15-20261220'
vite build --mode sales-storefront
tsc -b
eslint "src/config/{appMode,storefront}.ts" "src/api/{auth,client}.ts" "src/router/index.tsx" "src/salesRelease/{storefrontEntry,localBilling,storefrontOrder,storefront.test}.ts" "src/pages/auth/{EmailVerifyPage,SignupPage}.tsx" "src/pages/public/{TrackDetailPage,SubscriptionPlanPage}.tsx" "src/pages/subscriber/{SubscriptionPaymentPage,SubscriptionManagePage,SalesMemberNotice}.tsx" "src/layouts/{MainLayout,PlayerBar,AdminLayout}.tsx" "vite.config.ts" "vite.config.test.ts"
prettier --check "src/config/{appMode,storefront}.ts" "src/api/{auth,client}.ts" "src/router/index.tsx" "src/salesRelease/{storefrontEntry,localBilling,storefrontOrder,storefront.test}.ts" "src/pages/auth/{EmailVerifyPage,SignupPage}.tsx" "src/pages/public/{TrackDetailPage,SubscriptionPlanPage}.tsx" "src/pages/subscriber/{SubscriptionPaymentPage,SubscriptionManagePage,SalesMemberNotice}.tsx" "src/layouts/{MainLayout,PlayerBar,AdminLayout}.tsx" "vite.config.ts" "vite.config.test.ts"
vitest run src/salesRelease vite.config.test.ts src/test/salesQuoteJourney.integration.test.tsx src/test/salesCandidate.test.tsx src/test/b2CheckoutPlayer.integration.test.tsx src/router/TrialSessionBoundary.test.tsx src/api/downloads.test.ts src/pages/auth/EmailVerifyPage.test.tsx src/pages/auth/SignupPage.test.tsx src/pages/subscriber/SalesMemberNotice.test.tsx --maxWorkers=3
```

Build, TypeScript, focused ESLint and Prettier passed. Vitest at 18:57 KST passed 221 tests across 14 files in 13.24 s. Earlier Vite config loading in the browser-like test environment and type errors were resolved by placing the config assertions in the Node config suite. Formatting discrepancies were corrected before the final check.

Final local output SHA-256 from Get-FileHash:

- index.html — 372F5B0CB880412150F6C5F16A0361C7CF4B09A0955056FD438E2B86CDDC801E
- assets/main-D52g6OK5.js — C23FA6F5B2DD59C3153B42DC9E8F62AF5145089B19E778AD55AF5D383CACB368

## Limits and rollback

Only the fixed local fixture is enabled. Other plans, unsupported mutations, real email, provider flows and operational readiness remain outside this gate. Stop serving the isolated output to roll back. No deployed app, data, backup schedule or Git history changed here.
