# Local sales checkout browser acceptance

2026-11-24 KST · QA · [WI016 handoff](WI-20261124-ATS-016-handoff.md) · [REQ006](../user/REQ-20261124-ATS-006.md).

The [browser check](../../scripts/validation/feature-trial/checkout-notices.cjs) drives the compiled selling application through its checkout route in headless Chrome. Each case gets a fresh browser context, synthetic member and prepared order. The fixture intercepts API responses and substitutes an empty font stylesheet. Unexpected requests are blocked and fail the check. No provider SDK request was observed.

## Reproduction

1. In `frontend/`, set `VITE_APP_MODE=selling` and run `npm.cmd run build -- --outDir ../build/WI-20261124-ATS-016/ui`. TypeScript and Vite completed successfully.
2. From the repository root run `node scripts/validation/feature-trial/checkout-notices.cjs` with Playwright installed or `PLAYWRIGHT_MODULE` pointing to the installed module. Set `CHROME_PATH` to the installed Chrome executable.
3. Confirm five PASS lines per viewport and exit code zero. The preview binds to an ephemeral loopback port. Browser contexts, Chrome and the listener are closed in finally blocks. The script verifies the listener has stopped.

| Prepared order | Observed before payment action | Desktop 1440 × 900 | Emulated mobile 390 × 844 |
| --- | --- | --- | --- |
| TEST | Test subscription with no real charge, action enabled | PASS | PASS |
| LIVE monthly | First charge ₩9,900 and monthly renewal, action enabled | PASS | PASS |
| LIVE annual | First charge ₩99,000 and yearly renewal, action enabled | PASS | PASS |
| LIVE card re-registration | Actual recurring card registration, immediate charge 0 won, action enabled | PASS | PASS |
| Missing client key | Invalid preparation message, charge action disabled | PASS | PASS |

Each case observed one correctly formed order preparation request. The initial fixture run failed its request allowlist on the app font stylesheet and member subscription status read. Both were added to the intercepted fixture paths and the full matrix was rerun. No product code changed in WI016. The fixture amounts are synthetic and do not set product prices. This verifies the customer-facing pre-payment screen and enabled states. Actual transactions, provider authentication and physical devices require separate evidence.
