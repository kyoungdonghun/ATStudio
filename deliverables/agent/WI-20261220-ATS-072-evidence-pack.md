# Evidence Pack — WI-20261220-ATS-072

## Summary

On 2026-12-20 KST, qa-integ reviewed the loopback relay and exercised the ⑮ storefront in Windows Chrome on main 2076274 with working changes. [Request](../user/REQ-20261220-ATS-022.md) · [Summary](../user/WI-20261220-ATS-072-summary.md)

## Scope / DoD Check

- [x] Exercise the compiled storefront and owned local app using synthetic credentials, billing, SMTP, MySQL and a WAV fixture.
- [x] Navigate the desktop menus, compare subscriber and administrator evidence, and test other-account and administrator restrictions against the application.
- [x] Check rejected payment parameters and consent, a lost provider response, a lost browser response and concurrent confirmation.

## Reference Documents

The [handoff](WI-20261220-ATS-072-handoff.md) supplies the following under `.claude/config/context-injection-rules.json` for qa-integ integration review.

| Tier | Pointers | Use |
| --- | --- | --- |
| 0 | docs/standards/core-principles.md, development-standards.md, documentation-standards.md, glossary.md, frontend-standards.md | Scope, coding, evidence and UI |
| 1 | docs/policies/quality-gates.md, security-policy.md, access-control-policy.md, versioning-policy.md | Denials, isolation and artifact identity |
| 2 | docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md | Current state and reproducible integration evidence |

Prior review scope covers items 057–069, especially [app](WI-20261220-ATS-064-evidence-pack.md), [relay](WI-20261220-ATS-067-evidence-pack.md) and [browser](WI-20261220-ATS-068-evidence-pack.md).

## Evidence Pointers

- [Relay](../../scripts/validation/sales_storefront_relay.py) and [tests](../../scripts/validation/test_sales_storefront_relay.py) pair 15r web with the 14r app and compare all 129 route signatures by full match. The original ⑮ relay applied a multipart-scale size limit to JSON writes and accepted query strings. Registration, login, refresh, prepare, consent and confirm now require query-free JSON requests up to 16 KiB. Logout also allows the [client's empty POST](../../frontend/src/api/auth.ts), retaining origin, version and query checks. A relay denial omits the sales marker. The tests distinguish that denial from the upstream app's version-checked 403.
- [Chrome child](../../scripts/validation/sales_storefront_browser.cjs) replaces direct page loads in the purchase and operator paths with visible links and checks browser time origin across each menu transition. It uses the current synthetic session for role checks and accepts an API denial only with the expected marker. It prints bounded step/status labels only.
- [Runner](../../scripts/validation/sales_storefront_browser.py) and [existing database checks](../../scripts/validation/sales_journey_browser.py) compare mock counts and SQL joins on each fresh fixture. Pending-provider checks include a checkpoint before the first valid consent.
- 14r JAR SHA-256 `45eebb13f2c52b57d047519a399f853be5e7d6e3546f546758e04924fcde8f02`. Web `ats-local-15r-20261220` supplied 153 served files, including index.html and index-BU1r-Kqb.js. Entry SHA-256 `1ff7f0bf60b174f7ffd21cac40b2a65a2cdb68cff519022aaf27a9cb437e9146`.

## Commands & Outputs

Use local Chrome and PLAYWRIGHT_MODULE pointing to the installed Playwright Core. Reserve loopback ports 18083 and 18084.

    python -B scripts/validation/test_sales_storefront_relay.py
    node --check scripts/validation/sales_storefront_browser.cjs
    python -B scripts/validation/sales_storefront_browser.py mail
    python -B scripts/validation/sales_storefront_browser.py provider lost race

## Tests

Relay tests passed 11/11, including all 58 page patterns, then 12/12 after adding an empty logout regression. Node syntax and compiled asset preflight passed. Chrome used 1440 × 960. Each case required explicit confirmation of the local email link after token removal and all six checkout checks. These runs cover the intermediate web hash above.

The MA observed a mobile 403 on logout with the first JSON guard. The SPA sends no body or media type. The relay now accepts that empty logout and retains the version, origin and query checks. The added mobile case uses 390 × 844, login-to-signup navigation, visible mobile menus, a profile round-trip, a purchase, logout 204 and a different member in the same document.

The first packaged mobile replay after fixing logout returned 204, then failed because the checker expected an empty history page for a non-subscriber. The [frontend standard](../../docs/standards/frontend-standards.md#L405), [testing guide](../../docs/client/testing-guide.md#L60) and [subscriber guard](../../frontend/src/router/SubscriberRoute.tsx) specify subscriber-only access to /downloads. The checker now clicks that link and requires the marked 403 NO_ACTIVE_SUBSCRIPTION response, a redirect to /subscriptions, a visible plan selector and no stale buyer data or redownload action. It retains separate empty history, track ID and license API checks and the other account's order and license 404 checks. The product guard did not change. Node syntax passed after the correction. [073](WI-20261220-ATS-073-handoff.md) owns the packaged rerun including this case and the logged-out return-path fix.

The MA reported that the corrected run passed the account switch, subscription redirect and empty license screen but stopped during ownership checks. No unexpected API status was recorded. A separately instrumented fresh fixture passed with seven expected no-subscription responses and a denied license detail. The cause of the earlier stop remains unconfirmed. The child now labels individual role checks, classifies failures with fixed labels and a local script line number, and waits for network idle and pending subscription responses after the denied detail before closing that context. It emits no request path, response body or exception text. No automatic retry or relaxed assertion was added. Node syntax passed after this diagnostic change. Final runtime evidence belongs to 073.

    python -B scripts/validation/sales_storefront_browser.py mobile mail lost race provider

- Mail passed. The buyer chose personal Standard monthly at KRW 9,900, saw the active subscription and navigated through tracks, detail, download history and licenses. Two WAV hashes matched. One download record, license and license period matched the verified buyer and order. The operator's dashboard, payment and license menus showed the matching order, buyer, amount, license and track.
- A second member saw empty download history, track IDs and licenses. The buyer's order outcome and license returned 404. Administrator orders and both user license endpoints returned 403. The administrator and second member each received 403 for download and checkout preparation. Checking the app response marker prevents a local relay block from satisfying these cases.
- Provider passed. A different plan, annual cycle, billing-only purpose, changed amount, wrong mock key and missing quote returned 403. Incomplete consent and confirmation before consent returned 400. Only the legitimate prepared order and quote existed, with zero attempts, consents, mock requests or grants at the checkpoint. After valid consent the mock accepted once and disconnected. The pending state survived a manual status check, with one attempt, zero successful grants, payments, downloads, licenses or success notices, and HTTP 403 on download.
- Lost browser reply passed. Chrome did not receive the upstream 200. It read the same completed order and displayed the active subscription. The buyer could also reach that screen from the subscription tab of the profile.
- Concurrent confirmation passed with upstream 400 and 200, both withheld from the browser. Chrome read the matching completed order and displayed the active subscription. Both browser loss cases had exactly one mock charge, one active subscription, one queued success notice and zero licenses or downloads. No listener remained on either port after teardown.

## Risks / Rollback

Desktop local simulation only. No native nginx, provider sandbox or live payment, external email delivery, remote service, backup, Git writes or real data. The success notice is checked as queued. Annual purchase, subscription changes and cancellation remain outside this restricted flow. The process disposes only its local fixtures. Rollback would restore these four checker files together with the matching earlier synthetic build. The separate HOLD and operating services are unchanged.
