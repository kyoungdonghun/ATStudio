# Evidence Pack · WI-20261220-ATS-094

## Summary

On 2026-12-20 KST, qa-integ independently reviewed the stage 18 browser checker on Windows, main 2076274 with working changes. The earlier single future offer did not test successive revisions or withdrawal after expiration.

## Scope and DoD

- [x] Keep older identities and restrict new fixtures to the local pricing release.
- [x] Compare each visible choice with its offer, decision row, owner and queued confirmation.
- [x] Add monthly and annual cases for a prior approval, a stale submission and withdrawal after the paid term.
- [x] Test the local guards and hand actual Chrome and MySQL execution to WI-095.

## Reference documents

The [handoff](WI-20261220-ATS-094-handoff.md) and [REQ-028](../user/REQ-20261220-ATS-028.md) supply qa-integ context. The baseline is [WI-090](WI-20261220-ATS-090-evidence-pack.md). Tier 0 covers core principles, development, documentation, glossary and frontend standards. Tier 1 covers quality, security, access control and versioning. Tier 2 includes the decision entry and evaluation template. The project context injection rules apply to this integration review.

## Evidence pointers

- [Chrome runner](../../scripts/validation/sales_storefront_browser.cjs) binds each action to one dated panel and checks decisionVersion, exact POST count, persistent status, stale denial and cross-account denial. The retry case expects the paid endpoint to deny access while the member can still withdraw. It checks download denial before and after withdrawal and denies renewed acceptance or refusal.
- [Fixture coordinator](../../scripts/validation/sales_storefront_browser.py) checks the local owner, version, disposable database and server UUID. The revision case inserts a historical acceptance for the current price and schedules tomorrow's event in the fixture. The three UI actions must preserve the historical row. The retry case accepts through the page, then shifts a single synthetic purchase and offer into the retry interval. It preserves the original queued notice and checks the new withdrawal notice against the shifted date.
- [Database assertions](../../scripts/validation/sales_journey_browser.py) join each pending confirmation to the expected decision and owner, price values and dates. Each case requires one synthetic charge. Active deliveries preserve one file history row, remaining quota and original proof on redelivery. The expired fixture expects zero deliveries or licenses.
- [Guard tests](../../scripts/validation/test_sales_storefront_relay.py) cover request forwarding, stale response propagation, invalid modes, unmatched inserts, loss of ownership and fixture restrictions.

## Commands and tests

From scripts/validation in a fresh PowerShell process

    node --check sales_storefront_browser.cjs
    python -B -m unittest test_sales_storefront_relay
    $env:ATS_STOREFRONT_LEGACY='15'
    python -B -m unittest test_sales_storefront_relay
    Remove-Item Env:ATS_STOREFRONT_LEGACY
    $env:ATS_STOREFRONT_PRICING='18'
    python -B -m unittest test_sales_storefront_relay

Syntax passed. All three modes passed the same 30 tests using ephemeral loopback listeners with stubbed upstreams. The initial 28 cases preceded the two retry guard tests.

WI-095 runs the following with the corresponding local Java and web artifacts and the pricing override.

    python -B -u sales_storefront_browser.py monthly-decision annual-decision monthly-revision annual-revision monthly-retry annual-retry

## Risks and rollback

The previous approval is a fixture with no historical mail insertion. The retry timeline uses synthetic dates and provider receipts. It does not invoke a scheduled renewal, external provider, real delivery or operational backup. The upstream and same-machine browser evidence belongs to WI-095. Remove the pricing override and use the matching earlier bundle for the old cases. Reverse only the WI-094 changes to the four linked validation files when reverting this checker.
