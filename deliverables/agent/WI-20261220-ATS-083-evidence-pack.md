# Evidence Pack · WI-20261220-ATS-083

## Summary

Existing members retained access in the stage 16 disposable environment after changes to the catalog. New purchases at changed prices stayed blocked.

## Scope / DoD Check

- [x] Keep the [stage 16 checks](WI-20261220-ATS-080-evidence-pack.md) and monthly-only legacy boundary.
- [x] Add two isolated price-change journeys and test fixture guards.
- [x] Reconcile local browser, application and database results under [REQ-025](../user/REQ-20261220-ATS-025.md).

## Reference Documents

Context from the [083 handoff](WI-20261220-ATS-083-handoff.md) under the qa-integ context injection rules.

| Tier | Sources | Use |
|---|---|---|
| 0 | Core, development, documentation, glossary and frontend standards | Local scope and evidence |
| 1 | Quality, security, access control and versioning policies | Isolated fixtures and role boundaries |
| 2 | Decision index, evaluation template and React guidance | Cross-layer verification |

## Evidence Pointers

- [Fixture runner](../../scripts/validation/sales_storefront_browser.py) verifies the accepted charge, original quote, matching paid period, one active grant and no prior delivery before the catalog update. The update requires a matching disposable MySQL server UUID, release, buyer, plan, initial prices and paid cycle. The existing administrator case changes only the monthly price after delivery.
- [Chrome child](../../scripts/validation/sales_storefront_browser.cjs) reloads the authenticated page and revisits subscription management through the profile. It checks denial of a new purchase, both audio hashes, history, ownership boundaries, license dates and operator evidence. Annual orders include the administrator estimate.
- [Assertions](../../scripts/validation/sales_journey_browser.py) compare the stored price, dates and order relationships before and after delivery. [Guard tests](../../scripts/validation/test_sales_storefront_relay.py) cover the allowed cycle and refusal of unowned, mismatched and legacy fixtures.

## Commands & Outputs

Windows, 2026-12-20 KST, main at 2076274 with working files. From scripts/validation, qa-integ ran the following in separate shells for each mode.

    node --check sales_storefront_browser.cjs
    python -B -m unittest test_sales_storefront_relay
    $env:ATS_STOREFRONT_LEGACY='15'
    python -B -m unittest test_sales_storefront_relay

Syntax passed. All 19 tests passed in the default mode and again in legacy mode. The second run covers the same tests.

## Tests

The MA ran the following with the isolated Playwright module and no legacy override.

    python -B -u scripts/validation/sales_storefront_browser.py annual-reprice monthly-reprice
    python -B -u scripts/validation/sales_storefront_browser.py annual mail

The original annual and monthly journeys passed as well. Each rejected the opposite cycle amount with HTTP 400 and produced one charge, subscription, queued success notice and license upon correct submission. Browser batch exit code was 0. Independent review remains pending.

Both Chrome journeys passed. One simulated charge, one subscription, one pending success notice and one license remained per fixture. The catalog changed from KRW 9,900 / 99,000 to 12,900 / 129,000 before the first file request. Refresh and profile navigation kept the original cycle and expiration. The new preparation returned 403. Both initial delivery and repeat delivery matched the expected audio hash. The annual administrator saw the original KRW 9,900 monthly list price.

The [application tests](WI-20261220-ATS-081-evidence-pack.md) passed 146 cases and the [web tests](WI-20261220-ATS-082-evidence-pack.md) passed 683 cases. The MA counted 58 pages, 153 assets and 129 routes including all 125 earlier operations. Aggregate web SHA-256 was `607a3be33cd3d39383664f8e5d0e732c2f8792c6a8e071368d7f1f610d91b82e`. The JAR and index were independently checked on disk against the identities reported by the MA. The index SHA-256 was `ef86b9ce52fc2ebb1fa9d85d61caf8518c94f43fac81ed90cb7c77c95243f5ea`.

MA reproduced the issue with the original JAR `2b63d8b8998fde29521dcb8f39a658677a656bd91f3d0f7d1b2b974c9c090936`. Following one simulated annual purchase for KRW 99,000 the isolated catalog used monthly/yearly pairs of 12,900/99,000, 9,900/129,000 and 12,900/129,000. The authenticated subscription was ACTIVE but all three file requests returned HTTP 403. New preparation returned 403. One order and zero licenses remained.

MA repeated the annual MySQL fixture with JAR `d15756a3c00cee7c9e87ef5fcc061e4ec069e3c52df0b0d1c12d6ad36eae0030`. The same three catalog pairs, 11,000/110,000 and the restored 9,900/99,000 with an effective YEARLY price of 119,000 in subscription_price_changes all passed. The last response included yearlyPriceVersion. Each subscription query returned ACTIVE. All five downloads returned HTTP 200 with matching SHA-256 hashes. Every fresh preparation returned HTTP 403. One order, one simulated charge, one download record and one license remained. After changing only the monthly list price in sales_payment_period to 8,250 the next delivery returned 403.

## Risks / Rollback

The local price update models a changed catalog only. It does not exercise a scheduled price change, renewal collection, customer notifications, a live merchant or native mobile hardware. Discard the disposable fixture and reverse only the 083 script changes if required. No operational server, real customer data or backup schedule changes.
