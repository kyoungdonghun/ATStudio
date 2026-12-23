# Evidence Pack · WI-20261220-ATS-077

## Summary

On 2026-12-20 KST the independent cr review connected the read-only annual refund preview to the stage 16 administrator payment list and fixed the local expiry display for time zones west of UTC. Windows, main 2076274 plus working files. [REQ](../user/REQ-20261220-ATS-024.md) · [Summary](../user/WI-20261220-ATS-077-summary.md).

## Scope / DoD Check

- [x] Review the existing checkout, callback, active period and license display against the annual and monthly fixtures.
- [x] Guard the administrator estimate against a wrong basis, period, deduction, role or stale response. Keep refund mutations closed on stage 16.
- [x] Run focused tests, type checking, lint, formatting and isolated storefront build comparison. No new endpoint, provider operation, environment change, operational access, backup change or Git write.

## Reference Documents (Tier 0-2)

The [handoff](WI-20261220-ATS-077-handoff.md) identifies Tier 0 core principles, documentation, development, glossary and frontend standards, Tier 1 quality, security, access and versioning, and Tier 2 decision index, evaluation template and React guidance. Applied the cr review role and the tier pointers under `.claude/config/context-injection-rules.json`. [Prior web](WI-20261220-ATS-074-evidence-pack.md) · [prior journey](WI-20261220-ATS-076-evidence-pack.md) · [new lab](WI-20261220-ATS-079-evidence-pack.md).

## Evidence Pointers

- [Quote verification](../../frontend/src/salesRelease/requests.ts) and [fixture order](../../frontend/src/salesRelease/storefrontOrder.ts) check five confirmations plus renewal consent, product, cycle, current fixture amount, next billing amount, monthly list price and next calendar date. [Checkout](../../frontend/src/pages/subscriber/SubscriptionPaymentPage.tsx) consumes the tab purchase before confirmation. The read-back compares authenticated user, order purpose, cycle, plan, agreement, subscription dates and callback amount. [License history](../../frontend/src/pages/subscriber/LicenseDetailPage.tsx) uses stored order periods and recording data. The cross-record DB and browser tests belong to the MA.
- [Subscription display](../../frontend/src/pages/subscriber/SubscriptionManagePage.tsx) now formats the validated local date directly in the isolated storefront. Converting a date-only ISO string to a JavaScript local instant moved the day back west of UTC. [Regression](../../frontend/src/salesRelease/storefrontAccess.test.tsx) checks the exact annual expiry.
- The original [administrator view](../../frontend/src/pages/admin/PaymentOperationsPage.tsx) provided a generic refundable balance. The dedicated annual calculation existed on a different restricted entry. [Fixture predicate](../../frontend/src/config/storefront.ts) limits the new button to a completed stage 16 annual TOSS payment with a valid row, order and KRW 99,000 paid. The ordinary refund request, approval and execution controls remain unavailable on this fixture. The earlier monthly storefront and B2 do not opt in.
- [AnnualRefundPreview](../../frontend/src/pages/admin/AnnualRefundPreview.tsx) calls the existing [administrator API](../../frontend/src/api/admin.ts) with a case reference, evidence reference, Seoul receipt time, used extras and confirmation of no subsequent use. The server owns the decision. UI compares its quote with the fixed original KRW 9,900 fixture and the paid row. The UI checks complete clamped anniversaries from the original day, extras, prior returns and a zero floor. The selected payment and session key reset the form. Editing clears the result and confirmation, cancels a pending request and discards late data.
- [Regression tests](../../frontend/src/pages/admin/AnnualRefundPreview.test.tsx) exercise the page through the Axios interceptor and a synthetic response adapter. The three-month case is KRW 99,000 less 3 × 9,900 = 69,300. A quote using 8,250 and returning 74,250 is refused. January 31 to March 30 still counts one month. February 29 to the following February 28 counts twelve.

## Commands & Outputs

From `frontend`, with local `node_modules/.bin` on the process path. Run the time-zone test in a separate shell.

    $env:TZ='America/Los_Angeles'
    vitest run src/pages/admin/AnnualRefundPreview.test.tsx src/salesRelease/storefrontAccess.test.tsx --maxWorkers=2

    vitest run vite.config.test.ts src/salesRelease src/pages/admin/AnnualRefundPreview.test.tsx src/pages/admin/PaymentOperationsPage.test.tsx src/pages/public/SubscriptionPlanPage.test.tsx src/pages/subscriber/SubscriptionPaymentPage.test.tsx src/pages/subscriber/SubscriptionPaymentReplay.test.tsx src/pages/subscriber/SubscriptionSession.test.tsx src/pages/subscriber/ProfilePage.test.tsx src/pages/subscriber/SubscriptionManagePage.test.tsx src/utils/loginReturn.test.ts src/api/adminContracts.test.ts --maxWorkers=3
    tsc -b
    $files='src/config/storefront.ts src/api/admin.ts src/pages/admin/AnnualRefundPreview.tsx src/pages/admin/PaymentOperationsPage.tsx src/pages/subscriber/SubscriptionManagePage.tsx src/salesRelease/storefrontAccess.test.tsx src/pages/admin/AnnualRefundPreview.test.tsx'.Split(' ')
    eslint $files
    prettier --check $files
    $env:ATS_SALES_RELEASE_ID='ats-local-16-20261220'
    vite build --mode sales-storefront

## Tests

The initial targeted run returned 52 passes and one assertion failure. The DOM normalized the exact second to a trailing .000. The test now accepts both equivalent representations with no timezone conversion. The rerun passed 53 of 53 in the west-of-UTC process. The focused suite passed 667 tests in 17 files, including those 53. TypeScript passed. The initial lint run warned about a non-component export. Moving the payment predicate to the existing storefront configuration removed the warning. Final ESLint and Prettier checks passed on all seven changed web files.

The intermediate index SHA-256 was `ef163dc1131c3e4ce7bea2d76e96cbbd7f06a025831bd460e66fce4ce1c635d9`. After the edit-confirmation reset, login guard and formatting pass, cr built in memory using Vite `build({mode:'sales-storefront',build:{write:false}})` to avoid changing the bundle during a MA browser run. The MA then rebuilt the dedicated output. The following SHA-256 values were rechecked from disk and match the in-memory build.

| Artifact | SHA-256 |
|---|---|
| index.html | 3dec5fc0667ba6a3cc418347c811f206c4316fc827b16c2e8f2a0b36ded8f1d7 |
| assets/main-BjpiSXTF.js | 81c737a59c155001a96315dc6827ff454b7ef1ca82e48b495dd09ede63fa7d43 |
| assets/PaymentOperationsPage-CWddP25o.js | 1bd3cf5dd5e653bbfb956fa725bb199c6fe8563af5397d89b7008518863542ea |

## Risks / Rollback

The static fixture price is specific to stage 16. [SalesJourney](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesJourney.java) restricts download and billing POSTs to the unchanged test catalog. The existing member fixture check rejects a changed current catalog for subscription views. The separate repricing check concerns the original order and administrator estimate only. No claim of production price migration, actual refund, provider approval or live authorization. Stop serving the local build and return to the previous matching isolated bundle if necessary. Keep production and backup schedules unchanged.

## Follow-ups

[WI-080](WI-20261220-ATS-080-handoff.md) consolidates the MA browser and disposable database results separately. The independent web review did not start a listener or call a remote service.
