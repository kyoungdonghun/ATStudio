# WI-20261124-ATS-014 · Desktop and mobile browser acceptance

Completed locally on 2026-11-24 by browser-flow QA under REQ-20261124-ATS-005. The production-mode selling frontend used the loopback edge and real Spring APIs backed by isolated H2. Each of two new Chrome profiles registered a different synthetic member.

## Outcomes

| Browser action | Desktop 1440 × 900 and mobile layout 390 × 844 |
| --- | --- |
| Read three policy disclosures and submit signup | Exact fixture text visible for all three. Required consents checked. Marketing unchecked on desktop and checked on mobile. Registration 201. |
| Open link captured from outgoing fixture mail, then log in | Verification 200 and success heading visible. Password login 200. |
| Download without a subscription | 403 with NO_ACTIVE_SUBSCRIPTION. |
| Choose monthly plan and start first payment | Prepare 201, synthetic SDK callback reached the real checkout route, confirm 200. |
| Download and open license details | Chrome completed the file download. All 2,502 bytes matched the fixture SHA-256. The details dialog showed the full UUID. The two members had distinct UUIDs. |
| Cancel renewal and re-download before expiry | Cancellation 204, downloaded bytes matched the same original, same member UUID. |
| Run the expiry fixture and try re-download from the license list | 403 with NO_ACTIVE_SUBSCRIPTION. Reopening license details still showed the original UUID. |

Cross-check with WI012: one order, payment, license and original download row per member. Two provider-double charges total and zero additional charges. Chrome sessions closed. Test password files were removed on successful completion.

## Reproduction and receipts

1. Start a fresh WI012 fixture and WI013 selling preview on 127.0.0.1 ports 19412 and 19413. Use fresh output directories or archive previous runs separately.
2. Provide Playwright via local module resolution or PLAYWRIGHT_MODULE. Set CHROME_PATH to the local Chrome executable. Run from the repository root:

       node scripts/validation/feature-trial/sales-browser-journey.cjs desktop
       node scripts/validation/feature-trial/sales-browser-journey.cjs mobile

3. Compare the two ignored build/WI-20261124-ATS-014/{desktop,mobile}/browser-receipt.json files and the WI012 fixture's run/receipt.json. Signal the fixture and preview owners to stop their servers.

The first desktop signup attempt received 403 at the local proxy due to an upstream Host/Origin mismatch. The fixture confirmed CORS rejected it before registration. WI013 corrected Host forwarding and verified the actual validation handler was reachable. Both subsequent journeys started at signup and passed. The original failed status trace is preserved in the desktop build folder.

## Boundaries and references

Viewport emulation used desktop Chrome; handset operating systems, real mail delivery, Toss screens, real charges and production services were outside this run. The browser intercepted the Toss SDK locally and blocked a stylesheet request to cdn.jsdelivr.net. No application API was intercepted. The browser recorded the confirmation response and went on to exercise the resulting entitlement; post-confirmation redirect copy was not asserted. The expiry clock change was made by the isolated fixture.

The handoff injects docs/standards/core-principles.md, documentation-standards.md, development-standards.md and glossary.md; the security and quality policies; and the WI009–011 evidence. Dependencies are WI012 and WI013. The only code added by WI014 is the standalone validation runner, outside the application bundles. Removing this runner restores the previous validation tools.
