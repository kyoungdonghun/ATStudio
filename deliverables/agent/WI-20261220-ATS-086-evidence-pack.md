# Evidence Pack · WI-20261220-ATS-086

## Summary

The [earlier integration check](WI-20261220-ATS-083-evidence-pack.md) changed the base catalog before delivery. It could pass without checking continuity of a previously issued license after an effective price event. Three additional isolated cases cover that gap.

## Scope / DoD Check

- [x] Preserve prior cases and keep legacy launches separate.
- [x] Capture initial delivery and compare the existing license, terms, dates, quota and history after another delivery.
- [x] Check the preconditions and row counts on disposable fixtures. Leave Chrome and disposable MySQL runtime reconciliation to [087](WI-20261220-ATS-087-handoff.md).

## Reference Documents

The [handoff](WI-20261220-ATS-086-handoff.md) under [REQ-026](../user/REQ-20261220-ATS-026.md) provided the Tier 0 core, development, documentation, glossary and frontend standards. Tier 1 comprised quality, security, access control and versioning. Tier 2 included the decision index, evaluation template and React guidance. The qa-integ role owns validation code and its tests.

## Evidence Pointers

- [Runner](../../scripts/validation/sales_storefront_browser.py) handles `MEMBER_VERSION` after the first delivery. It checks owned stage 16, active release, server UUID, one paid fixture, first delivery and insert count. It inserts one current Seoul-date row in the price history and confirms base prices remain unchanged. The separate cancelled fixture models the local persisted state of the subscription and agreement without a cancellation request.
- [Chrome](../../scripts/validation/sales_storefront_browser.cjs) checks applied prices and a positive version for the selected cycle. The buyer sees the original expiration on re-entry. New preparation must fail. Both delivery hashes and all three usage counts must agree. The runner compares the v4 license code, order, quote, rights, initial recording timestamp, period and download row with their first-delivery snapshot. A later delivery can update the last delivery timestamp.
- [Database checks](../../scripts/validation/sales_journey_browser.py) require matching cancelled statuses and a recorded cancellation for the dedicated annual case. Existing successful cases require active grants and agreements.
- [Unit tests](../../scripts/validation/test_sales_storefront_relay.py) cover release ownership, cycle, price event count, required license, unchanged base, paired cancellation and UUID version.

## Commands and tests

On Windows, 2026-12-20 KST, main at 2076274 with working files, qa-integ ran the following under scripts/validation.

    node --check sales_storefront_browser.cjs
    python -B -m unittest test_sales_storefront_relay
    $env:ATS_STOREFRONT_LEGACY='15'
    python -B -m unittest test_sales_storefront_relay

Syntax passed. The same 24 checks passed in each mode. The MA owns fresh local execution of `sales_storefront_browser.py annual-version monthly-version annual-cancelled` without the legacy override and records the outcome separately.

## Risks / Rollback

The clock remains unchanged. These fixtures simulate persisted price and cancellation states on a single paid Standard term. They do not run a scheduler, a cancellation handler, a renewal, external payment, live mail or backup jobs. Discard the isolated databases via the harness. To revert, reverse only these extensions in the four validation files. Existing release restrictions remain in place.
