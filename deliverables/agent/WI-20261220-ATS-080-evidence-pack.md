# Evidence Pack · WI-20261220-ATS-080

## Summary

The independent review reproduced a wrong annual refund estimate on inconsistent payment evidence. The corrected application rejected the same fixture and retained the original purchase price in valid cases. All nine distinct local Chrome scenarios passed on the final candidate.

## Scope / DoD Check

- [x] Compare the [initial candidate](WI-20261220-ATS-076-evidence-pack.md) and corrected application on synthetic historical orders.
- [x] Match the web inventory, application package and API manifest on Windows, 2026-12-20 KST, `main` at `2076274` plus working files.
- [x] Reconcile WI-077 through WI-079 with the MA's local browser runs and [REQ-024](../user/REQ-20261220-ATS-024.md).
- [x] Keep production, the B2 download restriction and backup schedules unchanged. Release remains HOLD.

## Reference Documents (Tier 0-2)

The [handoff](WI-20261220-ATS-080-handoff.md) supplies the following context. The `re` assignment uses Tier 0 under `.claude/config/context-injection-rules.json`.

| Tier | Documents | Applied to |
|---|---|---|
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md` | Scope, ownership, test records and naming |
| 1 | `docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md` | Synthetic data, access and candidate identity |
| 2 | `docs/index.md`, `docs/templates/eval-report-template.md`, `.agents/skills/react-best-practices/AGENTS.md` | Earlier checkpoints and browser evidence |

## Evidence Pointers

- [SalesRefundPolicy](../../src/salesCandidate/java/com/atstudio/atstudio/service/SalesRefundPolicy.java) checks payment, entitlement and purchase evidence before calculating completed calendar months and deductions. The estimate uses the original monthly list price.
- [AnnualRefundPreview](../../frontend/src/pages/admin/AnnualRefundPreview.tsx) shows an administrator a read-only estimate for the stage 16 fixture. The browser independently checks dates, monthly list price and arithmetic. [WI-077](WI-20261220-ATS-077-evidence-pack.md) covers this integration, stale estimates and the calendar-date display fix.
- [WI-078](WI-20261220-ATS-078-evidence-pack.md) records the original failing regression and corrected purchase and renewal checks. It also records the shared-fixture assertion and Gradle variant collision before the sequential reruns.
- [Integration review](WI-20261220-ATS-079-evidence-pack.md) describes the application responses, isolated price change and joined MySQL assertions.
- WI-080 owns this pack, the [Korean report](../user/WI-20261220-ATS-080-summary.md) and the REQ-024 status only. The MA owns the runtime observations below.

## Commands & Outputs

The reviewer read the JAR under `build/sales-journey16-java/libs` and called `assets()` and `routes()` from [the local relay](../../scripts/validation/sales_storefront_relay.py) without starting a server. The web inventory hashes each response body, sorts paths and takes the SHA-256 of the concatenated UTF-8 lines `<lowercase body hash>  <path>\n`. All 125 earlier API entries were present among 129 operations. The manifest and the JAR's `BOOT-INF/classes/journey-routes.txt` matched after CRLF normalization. The inventory contained 58 page patterns and 153 assets.

| Artifact | SHA-256 |
|---|---|
| Corrected JAR | `2b63d8b8998fde29521dcb8f39a658677a656bd91f3d0f7d1b2b974c9c090936` |
| Final web inventory | `7d182b2d7fcf26ad4b8604f296b6159e391ba3206c9c43dc93847b4f32c4b711` |
| index.html | `3dec5fc0667ba6a3cc418347c811f206c4316fc827b16c2e8f2a0b36ded8f1d7` |
| main-BjpiSXTF.js | `81c737a59c155001a96315dc6827ff454b7ef1ca82e48b495dd09ede63fa7d43` |
| PaymentOperationsPage-CWddP25o.js | `1bd3cf5dd5e653bbfb956fa725bb199c6fe8563af5397d89b7008518863542ea` |
| API manifest, LF | `9cb5442ea21a3b36922def00b55d34c6a488a85e4453f15f85f3bff70d087b8f` |

## Tests

### Focused suites

| Owner | Verified checks | Evidence |
|---|---|---|
| cr | 667 tests in 17 files. Of those, 53 were also checked in America/Los_Angeles. TypeScript passed, as did ESLint and Prettier for the seven edited files. | [WI-077](WI-20261220-ATS-077-evidence-pack.md) |
| se | 152 candidate tests and 142 release tests. All passed. A synthetic renewal retained its original 99,900 monthly basis after a catalog change and rejected conflicting renewal terms. | [WI-078](WI-20261220-ATS-078-evidence-pack.md) |
| qa-integ | 17 relay tests in each of the current and earlier modes. Node syntax check passed. | [WI-079](WI-20261220-ATS-079-evidence-pack.md) |

The reviewer independently summed `tests`, `failures`, `errors` and `skipped` in `TEST-*.xml` under `build/test-results/test` and `build/sales-journey16-java/test-results/test` using Python ElementTree. All 294 tests were accounted for across six and fifteen suites with zero failures, errors or skips. Python zipfile compared the 791 entries beneath `BOOT-INF/classes/com/atstudio/atstudio/` to their release classes on disk. All matched.

### Candidate pairing

The first four annual Chrome cases passed on web inventory `7bf494a4ddf183baa8378cfbe29c843bf8393c2137d604162ae89122f6ecfa8f`. A subsequent frontend build at 19:51:51 KST changed the served inventory. Those four results are excluded from final-build counts. The reviewer verified the updated hashes at 19:52 KST.

From the project root, the MA used Chrome with the installed Playwright Core module referenced by `PLAYWRIGHT_MODULE`, the default stage 16 mode, Python assertions enabled and a separate disposable MySQL fixture per case.

    python -B -u scripts/validation/sales_storefront_browser.py annual annual-provider annual-race annual-mobile mail provider lost race mobile
    python -B -u scripts/validation/sales_storefront_browser.py annual annual-provider annual-race annual-mobile mail

Both invocations exited 0. For the final web inventory, the first supplied the monthly `provider`, `lost`, `race` and `mobile` cases. The second repeated all annual cases and the monthly desktop purchase so no result depends on which assets were loaded during the rebuild. At 19:59:29 KST the MA verified unchanged final web and JAR hashes, zero listeners on ports 18083 and 18084 and exit 0 from the scoped `git diff --check`.

- In `annual` and `mail`, submitting the other cycle's price returned HTTP 400. Each valid purchase produced one simulated charge, one subscription and one queued success notice. The quote, consent, order, payment period, entitlement and license agreed on one calendar year at KRW 99,000 or one calendar month at KRW 9,900. Both quotes specified the same amount for the next payment as for the initial purchase. The monthly basis was KRW 9,900. First and repeat deliveries matched the synthetic WAV hash, with one history row and one license in each fixture. A second account could not access the buyer's order or license. The administrator saw the corresponding payment and license.
- In `annual`, the member's estimate request returned 403. The admin request without the required confirmation returned 400. The authorized read-only estimate showed zero completed months, KRW 9,900 monthly and KRW 99,000 refundable. The interactive form retained both amounts after the current monthly price changed to KRW 12,900. No refund, refund case or entitlement decision was created.
- In `annual-provider` and `provider`, incomplete consent failed before issuance. One later simulated provider acceptance followed by disconnect left the order pending on repeated inquiry. No access, payment row, success notice or license was created.
- In `annual-race`, `race` and `lost`, the browser did not get a usable confirmation response. It recovered the completed order via status lookup. The concurrent submissions in each race led to one simulated charge, one grant and one pending notice per fixture. No license was issued in those three cases.
- In `annual-mobile` and `mobile`, emulated touch Chrome at 390 × 844 verified logout, switching users in the same tab, redirect of a user without a subscription, empty personal records and denial of a direct license URL with HTTP 404.

### Historical annual estimate on disposable MySQL

The MA ran a one-off `python -B -u -` probe using [journey](../../scripts/validation/sales_journey.py) with `stage16=True, annual=True` before and after the correction. The probe used one confirmed individual Standard order for KRW 99,000, all five checkboxes and renewal consent. There were no deliveries. The following steps describe the in-memory probe for reproduction only in a new disposable fixture.

1. Align synthetic order, consent, subscription, agreement, entitlement, payment and period dates to 2024-01-31 through 2025-01-31. Quote at 09:58, consent at 09:59 and approval at 10:00 KST on January 31. Set the current catalog's monthly price to KRW 15,000 while retaining both historical values of KRW 9,900.
2. Submit the administrator's `POST /api/admin/payments/refund-preview/{paymentId}/annual` using the dates below, valid references, no prior refunds and confirmation of no subsequent use. No real time elapsed between the synthetic dates.

| Receipt in 2024, KST | Complete months | Used extras, KRW | Estimate in both builds, KRW |
|---|---:|---:|---:|
| Feb 28 | 0 | 0 | 99,000 |
| Feb 29 | 1 | 0 | 89,100 |
| Apr 29 | 2 | 0 | 79,200 |
| Apr 30 | 3 | 0 | 69,300 |
| May 17 | 3 | 0 | 69,300 |
| May 17 | 3 | 1,300 | 68,000 |
| Dec 31 | 11 | 0 | 0 |

3. A receipt one second before approval and a separate request without the no-subsequent-use confirmation each returned HTTP 400 in both builds.
4. Change only `sales_payment_period.monthly_list_price` to 8,250 while keeping the quote at 9,900. The original JAR `cb1f8d3fc5ddda4150c7add510969a20f7b7b96dffdd03af5482f29314c0a8cd` returned the wrong May 17 estimate of 74,250. The corrected JAR returned HTTP 400. Each run ended with one simulated charge, zero refunds and zero refund cases.

## Risks / Rollback

The browser fixtures cover one synthetic individual Standard plan. Repricing exercises the historical administrator estimate only. The fixed fixture still restricts member views and downloads after a catalog change. The corrupted copy was deliberately injected locally. This checks conflicting sources and does not detect a coordinated rewrite of all sources. No production data was examined. Estimates do not exercise actual settlement, refund execution or entitlement correction. Real provider behavior, mail delivery, physical devices and native proxy behavior remain unverified by this review. The disposable harness cleans up its local state. Use the individual work items for code rollback. This report introduces no runtime change.
