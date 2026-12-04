# Required checkout acknowledgments

Verified on 2026-12-04 KST by local browser QA, under the [WI006 handoff](WI-20261204-ATS-006-handoff.md). Input copy was independently transcribed from the five checkboxes on page 13 of the client-supplied final AT.M terms PDF. The handoff records the relevant project standards.

## Browser checks

[checkout-notices.cjs](../../scripts/validation/feature-trial/checkout-notices.cjs) exercised the compiled selling SPA with a fresh context for each row and each viewport. Desktop Chrome used 1440 × 900 and Chrome mobile emulation used 390 × 844.

| Order fixture | Visible result and browser action | Mock card authorization calls per viewport |
| --- | --- | --- |
| TEST monthly subscription | All five exact labels, test notice, supplied renewal date and cancellation instructions | 1 after five selections |
| LIVE monthly subscription | Actual first charge ₩9,900, monthly cadence and supplied date 2027-01-04 | 1 after five selections |
| LIVE annual subscription | Actual first charge ₩99,000, annual cadence and supplied date 2027-12-04 | 1 after five selections |
| Card replacement | Immediate charge 0 won and a separate card registration action, zero purchase checkboxes | 1 |
| Missing client key | Preparation error and disabled payment action | 0 |
| Missing renewal date for purchase | Preparation error and disabled payment action | 0 |

All 12 cases passed. Every valid purchase started with all five controls unchecked. The browser confirmed the action stayed disabled while selecting the first four. From a full set, it removed each selection individually using Space, confirmed the action became disabled, pressed Enter and observed no authorization. It restored each with Space and used Enter on the enabled action. Across the six purchase orders this exercised 30 omissions. The mock recorded the expected single call, client and customer fixture identifiers, payment method, order ID, amount and local return URLs per permitted submission. All six purchase pages showed the cancellation path through 내 구독, 구독 취소 and 취소 확정.

Each of the five label texts responded to a desktop click or an emulated mobile tap. The labels, renewal date and cancellation instructions scrolled into view and every text line fit within the viewport and its clipping ancestors. These geometry checks used the default local font fallback.

The test intercepted API requests locally and replaced the provider SDK in memory. It rejected unexpected browser requests. The run ended with exit code 0 and checked that the local preview listener had closed. LIVE denotes a synthetic prepared order with a LIVE-format fixture key. No remote application, card authentication, payment or provider request was used.

## Reproduction and boundaries

1. In `frontend`, set `VITE_APP_MODE=selling` and run `npm.cmd run build -- --outDir ../build/WI-20261204-ATS-006/ui`. TypeScript and Vite succeeded.
2. From the repository root, set `CHROME_PATH` to Chrome and `PLAYWRIGHT_MODULE` to the installed Playwright module as needed. Run `node scripts/validation/feature-trial/checkout-notices.cjs`.
3. The [existing end-to-end local subscription journey](../../scripts/validation/feature-trial/sales-browser-journey.cjs) now explicitly checks all five required acknowledgments before continuing its synthetic first payment. Its syntax passed `node --check`. This run exercised the dedicated prepayment fixture. A complete replay of the existing signup-through-expiry journey was outside this browser run.

The browser confirms that a date supplied by the local order appears correctly. Server date derivation and rollover belong to the backend tests. Technical rollback uses the matching frontend, backend prepare response and earlier browser fixture together.

## Local component, backend and static checks

- The checkout Vitest suite passed all 122 tests.
- The seven focused Java test classes passed all 86 cases with zero failures, errors or skips. Coverage included the checkout response, month-end and leap-year billing dates, the initial charge and recurring renewal.
- TypeScript type checking passed. ESLint reported no warnings or errors in the changed frontend TypeScript files, and Prettier passed for the changed frontend TypeScript and CSS files.
