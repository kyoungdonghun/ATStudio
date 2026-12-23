# Evidence Pack · WI-20261220-ATS-091

## Summary

Stage 18 adds a single member pricing decision operation to the isolated storefront. Release remains on hold pending independent review.

## Scope / DoD Check

- [x] Compare artifact identity, route coverage and isolated account boundaries.
- [x] Verify concurrent submission and effective-date behavior against the MA's disposable MySQL evidence.
- [x] Reconcile final Chrome and renewal results.

## Reference Documents

The [handoff](WI-20261220-ATS-091-handoff.md) injects Tier 0 core principles, development, documentation, glossary and frontend standards. Tier 1 supplies quality, security, access and versioning policies. Tier 2 supplies the decision index, evaluation template and React standards. Role re follows the evidence rules in `.claude/config/context-injection-rules.json`.

## Evidence Pointers

- [REQ-027](../user/REQ-20261220-ATS-027.md), [Korean summary](../user/WI-20261220-ATS-091-summary.md). WI-091 owns these records only.
- [Application](WI-20261220-ATS-088-evidence-pack.md), [member screen](WI-20261220-ATS-089-evidence-pack.md), [browser verifier](WI-20261220-ATS-090-evidence-pack.md).

## Commands and Outputs

Windows, 2026-12-20 KST, `main` at `2076274` plus working files. WI-091 used Python with `ATS_STOREFRONT_PRICING=18` and the [relay](../../scripts/validation/sales_storefront_relay.py) inventory functions `routes()` and `assets()`. The aggregate hashes each asset, then hashes the concatenated hex digest, two spaces, URL and LF sorted by URL. All 129 prior routes remained, plus only `POST /api/user-subscriptions/me/price-changes/{changeId}/decision`. The app and web identified as `ats-local-18-20261220`. Inventory counted 58 pages and 154 assets.

| Artifact | SHA-256 |
|---|---|
| Local JAR | febec142df301eade3161231951ef592ec957f383d7a744f01b3f54aba40ce53 |
| Embedded pricing routes, LF | aa006f00a000839bdaceb382d2b0a206fde55ac62b9ef2fdb718eacc906cde56 |
| Web aggregate | ac1af0372e2779d3c10d03280b6a9315142e541ada4b8bcba73b7d5a6f964e07 |
| index.html | c213cc1e31cff1a0d4f38468bc57198e6c54027b3e2d2456d6d1744b73135237 |

WI-091 re-counted the 16 release XML suites with 164 passing tests, no errors, failures or skips. The compiled classes directory was absent on this pass after switching Gradle variants. WI-088 owns the earlier class-by-class comparison. WI-089 recorded 701 web tests, type, lint, formatting and build. WI-090 recorded the same 26 checks in each of three modes.

## Tests

The MA ran an in-memory Python probe using the [journey fixture](../../scripts/validation/sales_journey.py) with `stage16=True, annual=True, pricing=True`. The first probe referenced the stale RELEASE16 checker symbol during the initial GET before signup. A fresh run with the fixture identity passed.

1. After a single mock annual purchase, insert monthly and yearly increases taking effect tomorrow in the isolated database. Other member and administrator submissions returned 403. A different cycle, NEW_CHECKOUT and withdrawal before consent each returned 400. There were no decision rows.
2. Submit two simultaneous ACCEPT requests. Both returned ACCEPT. One decision and one CHANGE_CONFIRMED queue row persisted.
3. Set the annual effective date to today. Withdrawal succeeded and subsequent acceptance returned 400. The original file hash matched and there was still one order and one simulated charge.

### Renewal boundary

The [candidate H2 trial](../../src/salesCandidateTest/java/com/atstudio/atstudio/service/SalesOrderEvidenceIntegrationTest.java#L599) called the pricing service directly with an annual change from KRW 999,000 to 1,050,000. The simulated due date was two days ahead. Silence, refusal and withdrawal each suspended billing and produced no renewal order. Acceptance created one at the new price. Every case kept the expiry date and only the original purchase's provider calls. This checks renewal preparation. No renewed charge was submitted. Initial failures in the four new assertions came from comparing decimal scale. A numeric comparison fixed the test and all four passed in a focused repeat.

### Local Chrome

The MA set `ATS_STOREFRONT_PRICING=18` and ran the [browser harness](../../scripts/validation/sales_storefront_browser.py) with the local Playwright module.

    python -B -u scripts/validation/sales_storefront_browser.py monthly-decision annual-decision annual-cancelled annual-reprice

Both decision cases passed. Following one download the harness inserted a future change directly by SQL in disposable MySQL for the next Seoul date. No administrator scheduling API was opened. DECLINE, ACCEPT and WITHDRAW each persisted through reload. Each fixture retained one purchase, one payment-success queue entry and three choice confirmation entries, the same license and download row, one used download and four remaining. Another member's submission was denied. The annual stopped-renewal regression also passed.

The annual base-price regression passed too. Chrome finished all four cases with exit 0. At 20:59:03 KST the MA confirmed unchanged identities and no remaining test listeners. WI-091 verified that the 50 candidate XML results including the four new cases had no failures, errors or skips. Together with the release suite this gives 214 Java checks.

## Risks and Rollback

This local drill uses synthetic individual Standard orders and inserted price changes. It does not verify the real scheduler, provider, settlement, inbox delivery, live price announcement or deployment. Keep release on hold. Stop the isolated process and use the prior matching app, web and relay without the pricing override. Production, B2 restrictions and backup schedules were untouched.
