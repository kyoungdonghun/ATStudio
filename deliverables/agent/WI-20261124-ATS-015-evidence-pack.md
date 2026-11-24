# WI-20261124-ATS-015 · Subscription checkout notices

Completed locally on 2026-11-24 by frontend engineering under [REQ-006](../user/REQ-20261124-ATS-006.md) and the [WI015 handoff](WI-20261124-ATS-015-handoff.md). Tier 0 principles, development and documentation standards and glossary apply. The [WI014 report](WI-20261124-ATS-014-evidence-pack.md) records the earlier browser journey.

## Implementation and behavior

The existing checkout requests preparation on entry. It presents the validated response before a separate button starts the Toss SDK. The notice and SDK action now use the same prepared order. Only the public billing client key format accepted by `scripts/deployment/toss_sales_preflight.py` determines the environment. The rendered notice contains no key material. A missing or unrecognized mode follows the existing invalid-order path and disables SDK entry.

| Prepared order | Checkout notice |
| --- | --- |
| TEST subscription or card re-registration | States the action being tested and no real charge. |
| LIVE subscription | Shows the actual first amount and monthly or annual recurring cadence before SDK entry. |
| LIVE card re-registration | Describes registration of the actual recurring card, zero immediate charge, and separate plan-change confirmation. |
| Incomplete, unknown or non-ready order | Checkout cannot start and no environment notice is presented. |

## Reproduce

From `frontend/` on Windows, all four commands passed on the same source tree:

- `npm.cmd test -- src/pages/subscriber/SubscriptionPaymentPage.test.tsx` — 120/120. Prepared-order API and SDK were synthetic. Cases cover LIVE monthly/yearly and updating a payment method, TEST equivalents, incorrect role or mode, missing or malformed keys, missing checkout, non-ready agreement, preparation failures and callbacks.
- `npm.cmd run typecheck`
- `npm.cmd run lint` — zero warnings.
- `npm.cmd run build` — TypeScript and production Vite bundle.

The changed component and its regression suite are `frontend/src/pages/subscriber/SubscriptionPaymentPage{,.test}.tsx`. Static review of subscriber-facing checkout copy found no additional always-TEST notices. Existing callback and recovery behavior uses the same entry points. Restoring those two files to their prior versions reverts this change. This work used local simulated orders and SDK calls. Provider credentials, provider charging behavior and production deployment remain outside this verification.
