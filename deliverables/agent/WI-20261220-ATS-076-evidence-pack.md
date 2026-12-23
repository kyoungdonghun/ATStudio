# Evidence Pack · WI-20261220-ATS-076

## Summary

On 2026-12-20 KST, qa-integ prepared an isolated annual purchase and monthly regression on Windows main 2076274 plus working files. The MA runs Chrome on disposable MySQL fixtures. [REQ](../user/REQ-20261220-ATS-023.md) · [Summary](../user/WI-20261220-ATS-076-summary.md)

## Scope / DoD Check

- [x] Pair the local release IDs and retain the monthly 14r harness.
- [x] Pin one cycle and amount per provider fixture, reject the opposite amount and verify calendar boundaries.
- [x] Compare owner, quote, consent, payment, period, history and license in the browser checker.

## Reference Documents (Tier 0-2)

The [handoff](WI-20261220-ATS-076-handoff.md) supplies Tier 0 core principles, development, documentation, glossary and frontend standards, Tier 1 quality, security, access and version policies, and Tier 2 index, evaluation template and React guidance. Applied .claude/config/context-injection-rules.json for qa-integ, tiers 0 and 1. [Stage 15](WI-20261220-ATS-073-evidence-pack.md) documents the previous monthly contract.

## Evidence Pointers

- [Lab](../../scripts/validation/sales_journey.py) selects a separate 16 JAR and checks that its release marker matches. The provider accepts only the selected KRW 9,900 or 99,000 amount. Initial approval uses the inert synthetic auth value.
- [Relay](../../scripts/validation/sales_storefront_relay.py) pairs the isolated application and frontend. [Unit tests](../../scripts/validation/test_sales_storefront_relay.py) cover the wrong pair, annual guard for the earlier app and both charge amounts.
- [Browser runner](../../scripts/validation/sales_storefront_browser.py) and [Chrome child](../../scripts/validation/sales_storefront_browser.cjs) select the cycle. The desktop purchase cases submit the other amount after consent and require rejection before releasing the actual local confirmation. Browser traffic stays on the local origin.
- [Database assertions](../../scripts/validation/sales_journey_browser.py) join the verified owner, quote, five confirmations and renewal consent, order and payment, agreement and grant, success queue and license. The monthly list price remains 9,900. The next amount equals the purchase amount. The next date, subscription expiry and period end equal one calendar month or one calendar year from the start. The two license dates must match the original order period.

## Commands & Outputs

Run with Python assertions enabled. Use installed Chrome and the installed Playwright Core path in PLAYWRIGHT_MODULE. The MA owns the local browser ports.

    cd scripts/validation
    node --check sales_storefront_browser.cjs
    python -B -m unittest test_sales_storefront_relay

Node syntax passed. All 15 relay and fixture tests passed under the stage 16 pairing and also under ATS_STOREFRONT_LEGACY=15. The latter uses stub responses and temporary web files. Launching legacy Chrome would require its prior compiled assets and JAR.

An initial preflight checked 58 page patterns, 129 API operations and 153 served files. Served inventory SHA-256 using sorted body hashes and paths per WI-073 was 11e6c49409d20ee5538721b7d545af2a4861724909062defe95f573bc186f919. The main-D8W_1Lfv.js SHA-256 was 600d2e5d1135a73b0aebee4f6ed4faf97d62349467475cdf9f057d04f12cbb8e.

The initial Chrome run stopped before signup. A separate diagnostic showed two successful capabilities responses. The second web policy check still required the monthly 14r marker. After the [frontend correction](WI-20261220-ATS-074-evidence-pack.md), the inventory retained the same counts. [App evidence](WI-20261220-ATS-075-evidence-pack.md) covers the matching server package.

| Corrected candidate | SHA-256 |
|---|---|
| Web served inventory | 398c80693d1959ab1c417b79fe7089cc588cbbb2cb5a7de758c0243392148c20 |
| index.html | 03f29e4ce1ab544a0b8a7119ec2d2f74edfa49e453765d2428860409bd3ae90a |
| main-vdhI2ehT.js | cb0313d8e227346bed50c618446058ca64939b478924917ef69ee15c0eb2f895 |
| JAR | cb1f8d3fc5ddda4150c7add510969a20f7b7b96dffdd03af5482f29314c0a8cd |

## Tests

From the project root, the MA ran the following cases on the corrected web build.

    python -B -u scripts/validation/sales_storefront_browser.py annual mail annual-mobile provider lost race mobile

- **annual and mail** passed on desktop. Both crossed amounts returned HTTP 400. Each correct submission produced one issue, one charge, one active subscription and one pending success notice. Monthly list price was 9,900 for both. Annual amount and renewal quote were 99,000 with one calendar year of access. The monthly case used 9,900 for one calendar month. Both matched the database and the operator order and license screens. Original and repeat WAV hashes matched and each fixture kept one history row and one license.
- **annual-mobile** passed on emulated touch Chrome at 390 × 844 including logout 204, same-tab member switch, subscriber-only history redirect, empty own history and licenses and direct denial 404.
- **provider** passed. The monthly mock accepted once but disconnected. Confirmation returned 400. A repeat status query still showed an unresolved order. There was no active grant, payment record, history, license or success notice.
- **lost and race** passed. One upstream 200 was lost in transit. In the other case two concurrent deliveries returned 400 and 200, both hidden from the browser. Each fixture recovered the completed monthly order through a status check, with one charge, subscription and pending notice and no license.

- **mobile** also passed for monthly, including the 404 denial and same-tab separation. All seven cases exited successfully. At 19:40 KST the MA verified zero listeners at 18083 and 18084, unchanged web and JAR hashes and a clean selected diff check. Independent review is pending.

## Risks / Rollback

Only one synthetic individual Standard buyer and one synthetic recording are in scope. The success notice is a pending database entry. Real SMTP delivery, Toss TEST or LIVE, native proxy behavior, physical devices, renewal execution, cancellation and refunds require separate evidence. Stop the local disposable runner to roll back this exercise. Production, B2 download settings, backup schedules and Git history are untouched.
