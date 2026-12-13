# WI-20261213-ATS-084 · Checkout diagnostics and subscription refresh

## Summary and scope

On 2026-12-13 KST, the SE tested a local Windows working tree based on main 0d2299e. The checkout already contained uncommitted B2 changes. This work covers component behavior only. [Authorization](../user/REQ-20261213-ATS-008.md) · [Assignment and injected standards](WI-20261213-ATS-084-handoff.md)

## Evidence pointers

- [x] [SubscriptionPaymentPage](../../frontend/src/pages/subscriber/SubscriptionPaymentPage.tsx#L70) maps a single exact failure code to a fixed Korean hint. It does not display provider query text or change the order status. The existing DONE guard suppresses hints even when the subsequent subscription read fails.
- [x] [Confirmed checkout](../../frontend/src/pages/subscriber/SubscriptionPaymentPage.tsx#L173) invalidates only the authenticated subscriber's view after the existing canonical checks and commit guard. [In-memory notification](../../frontend/src/store/subscriptionInvalidation.ts) carries only a member identifier. [PlayerBar](../../frontend/src/layouts/PlayerBar.tsx#L152) reuses the current subscription request, cancellation and generation checks. The notification grants no access.
- [x] [Payment regressions](../../frontend/src/pages/subscriber/SubscriptionPaymentPage.test.tsx#L1041) and [player regressions](../../frontend/src/layouts/PlayerBar.test.tsx#L651) cover provider message suppression, malformed codes, server precedence, account isolation, a superseded response and unmount.

## Reproduction and results

Run from frontend using npm.cmd. Before wiring the fixes, the unsupported-card test could not find the hint, and the player test observed one request instead of two. The following final checks passed.

- `npm.cmd test -- src/layouts/PlayerBar.test.tsx src/pages/subscriber/SubscriptionPaymentPage.test.tsx` passed 165/165 in 5.30 seconds.
- Local ESLint with `--max-warnings 0` and Prettier with `--check` passed for the five linked source and test files. Tracked file whitespace checks passed.
- See WI085 for the mounted integration scenario. No real provider, credentials, account operations or server deployment were used by this assignee.

## MA final local checks

The MA reported the following checks at 14:08 KST on 2026-12-13. These totals include the focused cases above where applicable.

- `npm run typecheck`, ESLint and Prettier passed, covering six changed files for lint and formatting.
- With `VITE_APP_MODE=b2-test`, `vite build --outDir ../build/WI-20261213-ATS-084/b2-local-check` succeeded. The output contained the B2 marker and trial notice.
- Vitest passed 329/329 across ten files covering WI085 integration, subscription management, payment and replay, player, drawer, MainLayout, navigationFocus, shellCatalogRouterGaps and publicAuthShell.

## Risks and rollback

This invalidation operates within the active JS application only. The existing API remains authoritative. Revert just the linked hint mapping, signal and listener, related tests and new signal module together, retaining the earlier B2 work. Coordinate removal with the WI085 scenario. Independent review and deployed verification remain separate.
