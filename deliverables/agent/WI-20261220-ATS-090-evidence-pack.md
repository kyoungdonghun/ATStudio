# Evidence Pack · WI-20261220-ATS-090

## Summary

Added opt-in monthly and annual price decision scenarios to the isolated Chrome runner on Windows, 2026-12-20 KST, main 2076274 with local changes.

## Scope and DoD

- [x] Keep older fixture identities and manifests separate.
- [x] Restrict the decision route to the pricing mode, exact origin and JSON request contract.
- [x] Test the relay and fixture guards. [WI-091](WI-20261220-ATS-091-handoff.md) owns final browser and database execution evidence.

## Reference Documents

The [handoff](WI-20261220-ATS-090-handoff.md) and [REQ-027](../user/REQ-20261220-ATS-027.md) supply the qa-integ context. Tier 0 includes core principles, development, documentation, glossary and frontend standards. Tier 1 covers quality, security, access and versioning. Tier 2 covers the decision entry and evaluation template.

## Evidence Pointers

- [Local JAR](../../scripts/validation/sales_journey.py) and [relay](../../scripts/validation/sales_storefront_relay.py) pin the stage 18 build and pricing manifest. Mixed legacy and pricing modes are invalid.
- [Fixture](../../scripts/validation/sales_storefront_browser.py) inserts one next-day change after the original delivery in the owned disposable database. Base prices stay unchanged. [Chrome](../../scripts/validation/sales_storefront_browser.cjs) checks the new offer, each selection, reloads, active term, failed new prepare, file hash, quota and cross-account denial.
- [Database assertions](../../scripts/validation/sales_journey_browser.py) join the three decisions in order to the original owner, price revision and pending notices. The verifier retains the single mock charge and original license snapshot checks.

## Commands and Tests

Run in scripts/validation in fresh shells without inherited mode overrides.

    node --check sales_storefront_browser.cjs
    python -B -m unittest test_sales_storefront_relay
    $env:ATS_STOREFRONT_LEGACY='15'
    python -B -m unittest test_sales_storefront_relay
    Remove-Item Env:ATS_STOREFRONT_LEGACY
    $env:ATS_STOREFRONT_PRICING='18'
    python -B -m unittest test_sales_storefront_relay

Syntax passed. After the initial 25 tests, the future-date fixture guard raised coverage to 26 tests in each mode. All passed with ephemeral loopback listeners and simulated upstreams. These are the same cases repeated under three configurations.

The MA runs the following with Playwright, a matching stage 18 build and the pricing override above.

    python -B -u sales_storefront_browser.py monthly-decision annual-decision

## Risks and Rollback

The fixture inserts an event directly and does not schedule a change through an operator. No external provider, scheduler, delivery or backup is exercised. Stop the disposable process and unset the pricing override before using the prior matching bundle. Reverse only changes to the five linked scripts and the [relay tests](../../scripts/validation/test_sales_storefront_relay.py) for source rollback.
