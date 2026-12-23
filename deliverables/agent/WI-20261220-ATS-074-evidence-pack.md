# Evidence Pack · WI-20261220-ATS-074

## Summary

On 2026-12-20 KST qa-fe exercised the annual and monthly individual Standard checkout on the isolated storefront in Windows, main 2076274 plus working files. [Request](../user/REQ-20261220-ATS-023.md) and [summary](../user/WI-20261220-ATS-074-summary.md).

## Scope / DoD Check

- [x] Offer the existing monthly and annual plan options to the fixture buyer on the designated release.
- [x] Validate quote, consent context, cycle, callback amount, entitlement dates and read-only recovery.
- [x] Keep the earlier storefront monthly-only. Leave the operating B2 restrictions and scheduled work alone.

## Reference Documents

The [handoff](WI-20261220-ATS-074-handoff.md) identifies Tier 0 core, documentation, development, glossary and frontend rules, Tier 1 quality, security, access and versioning, and Tier 2 index, evaluation template and React guidance. See [previous frontend evidence](WI-20261220-ATS-070-evidence-pack.md) and [preceding journey](WI-20261220-ATS-073-evidence-pack.md).

## Evidence Pointers

- [Vite](../../frontend/vite.config.ts), [storefront bootstrap](../../frontend/src/salesRelease/storefrontEntry.ts) and [journey policy](../../frontend/src/salesRelease/journey.ts) pair 16 with 16. The previous 15r still pairs with 14r. The synthetic SDK remains in the storefront build.
- [Plan](../../frontend/src/pages/public/SubscriptionPlanPage.tsx), [fixture checks](../../frontend/src/config/storefront.ts) and [checkout](../../frontend/src/pages/subscriber/SubscriptionPaymentPage.tsx) restrict the order to the synthetic buyer, individual Standard and the matching cycle and amount. A response loss triggers an owned order lookup. The cycle of a recovered order must agree with the callback amount and the active agreement.
- [Order validation](../../frontend/src/salesRelease/storefrontOrder.ts) passes the selected cycle to the [quote checks](../../frontend/src/salesRelease/requests.ts). The shared [calendar helper](../../frontend/src/utils/purchaseReturn.ts) clamps next month or next year to the last day. The initial 16 subscription must end at the corresponding date.
- [Order tests](../../frontend/src/salesRelease/storefront.test.ts), [access tests](../../frontend/src/salesRelease/storefrontAccess.test.tsx) and [build tests](../../frontend/vite.config.test.ts) cover the two release IDs, KRW 99,000 annual vs 9,900 monthly, incorrect 8,250 monthly list price, dates including leap day, altered amounts and callbacks.

## Commands & Outputs

From frontend with the installed binaries on PATH, PowerShell

    $env:ATS_SALES_RELEASE_ID='ats-local-16-20261220'
    vite build --mode sales-storefront
    vitest run vite.config.test.ts src/salesRelease src/pages/public/SubscriptionPlanPage.test.tsx src/pages/subscriber/SubscriptionPaymentPage.test.tsx src/pages/subscriber/SubscriptionPaymentReplay.test.tsx src/pages/subscriber/SubscriptionSession.test.tsx src/pages/subscriber/ProfilePage.test.tsx src/pages/subscriber/SubscriptionManagePage.test.tsx src/utils/loginReturn.test.ts --maxWorkers=3
    tsc -b
    $files='vite.config.ts vite.config.test.ts src/config/storefront.ts src/api/auth.ts src/salesRelease/journey.ts src/salesRelease/storefrontEntry.ts src/salesRelease/storefrontOrder.ts src/salesRelease/storefront.test.ts src/salesRelease/storefrontAccess.test.tsx src/pages/public/SubscriptionPlanPage.tsx src/pages/subscriber/SubscriptionPaymentPage.tsx src/salesRelease/requests.ts src/utils/purchaseReturn.ts'.Split(' ')
    eslint $files
    prettier --check $files

The first build preceded the additional exact period check. The intermediate dist-sales-storefront index.html SHA-256 is 382be5b508d32a8288a8b7d50cad8eaf3039896c19a2b4e6d85f49d7c07318fa. assets/main-D8W_1Lfv.js SHA-256 is 600d2e5d1135a73b0aebee4f6ed4faf97d62349467475cdf9f057d04f12cbb8e.

## Tests

520 passed in the initial focused run. Two release-specific quote cases brought the second focused run to 522 passed in 14 files. The MA then observed that the browser could not reach the signup fields. Startup accepted the stage 16 capabilities, but the second [auth API](../../frontend/src/api/auth.ts) policy check still expected 14r. The updated API uses the same expected release as startup. The added auth regression accepts the new payload and rejects the old release under the new marker. The final run passed 523 tests in 14 files. Final index.html SHA-256 is 03f29e4ce1ab544a0b8a7119ec2d2f74edfa49e453765d2428860409bd3ae90a and main-vdhI2ehT.js SHA-256 is cb0313d8e227346bed50c618446058ca64939b478924917ef69ee15c0eb2f895. TypeScript, ESLint and Prettier passed. The browser, application and database evidence belongs to WI-075 and WI-076.

## Risks / Rollback

These checks do not cover provider authorization, backend scheduling, live renewals, refund execution, external mail or production. To stop local use, stop serving the isolated bundle and retain the earlier matching lab and evidence. No deployment, backup or Git writes.
