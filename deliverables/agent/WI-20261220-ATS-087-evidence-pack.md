# Evidence Pack · WI-20261220-ATS-087

## Summary

The local sales candidate retained paid access after automatic renewal was stopped and rejected conflicting payment or license evidence in isolated MySQL. All seven final Chrome scenarios passed.

## Scope / DoD Check

- [x] Reconcile [084](WI-20261220-ATS-084-evidence-pack.md), [085](WI-20261220-ATS-085-evidence-pack.md) and [086](WI-20261220-ATS-086-evidence-pack.md) with the [initial results](WI-20261220-ATS-083-evidence-pack.md).
- [x] Verify the release JAR, API manifest, web inventory and Java results on Windows, 2026-12-20 KST, `main` at `2076274` with working files.
- [x] Compare original and corrected behavior against synthetic paid, expired, revoked and inconsistent states.
- [x] Reconcile the final browser runs and close [REQ-026](../user/REQ-20261220-ATS-026.md) for the local scope.
- [x] Leave deployment on HOLD. No operational service, existing B2 download restriction or backup schedule was changed.

## Reference Documents

The [handoff](WI-20261220-ATS-087-handoff.md) supplies the following pointers. The `re` role requires Tier 0 under `.claude/config/context-injection-rules.json`.

| Tier | Documents | Purpose |
|---|---|---|
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md` | Ownership, implementation and evidence |
| 1 | `docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md` | Local isolation, access and candidate identity |
| 2 | `docs/index.md`, `docs/templates/eval-report-template.md`, `.agents/skills/react-best-practices/AGENTS.md` | Decision checkpoints and UI evaluation |

## Evidence Pointers

- [SalesJourney](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesJourney.java) checks the initial order, payment, accepted quote, original period and grant on the isolated Standard plan. An effective price change cannot authorize a fresh payment. [SalesLicenseEvidence](../../src/salesCandidate/java/com/atstudio/atstudio/service/SalesLicenseEvidence.java) also checks the stored quote link and original period end during repeat delivery.
- [Storefront](../../frontend/src/config/storefront.ts), [subscription management](../../frontend/src/pages/subscriber/SubscriptionManagePage.tsx) and [payment return](../../frontend/src/pages/subscriber/SubscriptionPaymentPage.tsx) distinguish a paid term with renewal stopped from completion of a new order.
- [Fixture runner](../../scripts/validation/sales_storefront_browser.py), [browser checks](../../scripts/validation/sales_storefront_browser.cjs) and [database assertions](../../scripts/validation/sales_journey_browser.py) cover price history, membership state, delivery hashes, license identity and quota.
- WI-087 owns this report, the [Korean summary](../user/WI-20261220-ATS-087-summary.md) and the REQ status. The MA owns the MySQL and Chrome observations.

## Commands & Outputs

The reviewer used Python with `-B` to read the JAR in `build/sales-journey16-java/libs` and call `assets()` and `routes()` from the [relay](../../scripts/validation/sales_storefront_relay.py) without opening a listener. The web fingerprint hashes UTF-8 lines of the form `<lowercase SHA-256 of body>  <path>\n` in sorted path order. There were 58 page patterns and 153 assets. The LF-normalized API manifest equaled `BOOT-INF/classes/journey-routes.txt` and retained all 125 prior routes among 129 operations. All 791 packaged application class names and bytes matched `build/sales-journey16-java/classes/java/main/com/atstudio`.

| Artifact | SHA-256 |
|---|---|
| Final JAR | `7788b3c892a735f62c59279fd5a15eb162b0805a66986c13185417183a696b51` |
| Web inventory | `58fbf6b7e056b0079162bf392eea2a1e6b6e53c39151f096dade2f406d88fadc` |
| index.html | `d26814b7ca94cfca1ca5b674c859b6aa227822692c6ef9d15070738a98a0e9f7` |
| main-B9d54uOA.js | `91b5ff60505b4e19a6f83c8e8baa500078ea8b5734ef1eabd5ea8d9972074c1e` |
| API manifest, LF | `9cb5442ea21a3b36922def00b55d34c6a488a85e4453f15f85f3bff70d087b8f` |

## Tests

### Focused checks

The reviewer summed the JUnit XML files under `build/test-results/test` and `build/sales-journey16-java/test-results/test`. The four candidate classes passed 98 tests and the 15 release classes passed 147, with zero failures, errors or skips. WI-085 reported 686 web checks in 17 files, including the 50 focused cases. WI-086 reported 24 relay checks in each mode, counted once. Individual packs document initial failures and corrections.

### Disposable MySQL and local HTTP

The MA used Python on standard input with [journey](../../scripts/validation/sales_journey.py), `stage16=True, annual=True`. A synthetic buyer paid KRW 99,000 once, downloaded one track and then encountered catalog prices of KRW 12,900 monthly and 129,000 yearly. The MA varied one record at a time and restored it before the next check. An initial attempt to set the confirmation mask to 15 was rejected by MySQL with error 3819. The constraint was retained and the invalid consent time was modeled by setting acceptance to quote expiration.

| Condition | Earlier observation | Final observation |
|---|---|---|
| Payment-period approval shifted to 2021, or mismatched transaction ID | Original `d15756a3` returned the file | Subscription and file both returned 403 |
| License quote link cleared, or original end increased by one day | Original returned the file | Valid subscription remained ACTIVE, file returned 404 |
| Automatic renewal stopped within paid period | Original returned 403 | Subscription CANCELLED, file returned 200 |
| Valid persisted lookup receipt with KRW and no payment key in the payload | Intermediate `7473c89b` returned 403 | Matching transaction IDs in payment and order, subscription and file returned 200 |
| Wrong currency, missing key and currency together, differing receipt key, invalid consent time, or monthly list price changed to 8,250 | Negative checks | Subscription and file both returned 403 |
| Revoked or expired, including after cancellation | Negative checks | Subscription and file both returned 403 |

Denied file requests left the last delivery time unchanged. Restoring consistent evidence permitted delivery again. The same license code and one download record, one license period and one simulated charge remained. Usage was one of five. The receipt check simulated persisted response shapes only.

In a second disposable fixture the MA set approval to 2025-12-20 at 10:00 KST and aligned the order, consent, payment, subscription, grant and period with a final paid day of 2026-12-20. Both subscription and agreement were CANCELLED. First delivery and repeat delivery on that date returned 200 with matching hashes. Moving the whole contract one day earlier made the end date 2026-12-19. Subscription and file returned 403 without changing the license code or timestamps. The machine clock was unchanged.

### Chrome

The MA used local Chrome with a fresh disposable MySQL fixture per scenario. From the project root with the local Playwright module selected and no legacy override, the batch was

    python -B -u scripts/validation/sales_storefront_browser.py annual-cancelled annual-version monthly-version annual-reprice monthly-reprice annual mail

- `annual-cancelled`, `annual-version` and `monthly-version` passed. After one delivery the harness inserted a price event effective on the current Seoul date. Monthly KRW 9,900 became 11,900 or yearly 99,000 became 119,000. The cancelled case also stopped renewal in the persisted subscription and agreement. The member returned through the profile page, retained the expiry date, received HTTP 403 on a new preparation and downloaded the same file again. All three usage checks showed one used and four remaining. The license UUID, order and quote references, dates, recorded rights, original issuance timestamp and download row matched the first delivery.
- `annual-reprice` and `monthly-reprice` passed after changing base catalog amounts before the first delivery. The administrator's annual estimate in the annual base-price and active annual price-event cases used the original KRW 9,900 monthly list price. No refund was executed.
- `annual` and `mail` passed. Each rejected the opposite cycle's amount with HTTP 400 before successful completion with the correct price.

The batch exited 0. Each case left one simulated charge, subscription, queued success notice and license. The MA verified unchanged package, web and script hashes, no listeners on the two local harness ports and a successful scoped `git diff --check` at 20:48:32 KST. The checks for another account covered order, license and history access. No external inbox was involved.

## Risks / Rollback

These checks cover one synthetic individual Standard plan in an isolated candidate. Price events and cancellation states are inserted into disposable fixtures. No external payment, renewal, cancellation request, refund, mail, live scheduler, production data or backup action was tested. Cross-record checks cannot rule out a coordinated rewrite of every source. Discard local fixtures through the harness and use the individual work items to reverse their scoped code changes if necessary. WI-087 introduces no runtime change.
