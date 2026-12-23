# Evidence Pack · WI-20261220-ATS-036

Independent web and proxy review. 2026-12-20 KST, Windows, main 2076274 plus uncommitted changes. [REQ](../user/REQ-20261220-ATS-012.md) · [Handoff](WI-20261220-ATS-036-handoff.md) · [Summary](../user/WI-20261220-ATS-036-summary.md)

## Scope and findings

- [x] A HOLD proxy could forward a RESTRICTED response from a mismatched app, exposing the test panel. The two nginx templates now hide any upstream mode header and set their own mode and build ID. HOLD also strips response cookies and enforces canonical host, port and path. The client validates the exact expected login, test user and sales flags, app ID and proxy header at bootstrap and before each JSON action. It also checks the proxy header on every JSON action response, including logout. Missing or combined headers stop the session. See [hold.ts](../../frontend/src/salesRelease/hold.ts) and [requests.ts](../../frontend/src/salesRelease/requests.ts).
- [x] The recording endpoint was exempt from inventory checks. An incomplete archive could pass without the local application and recording classes. [Bundle verification](../../scripts/deployment/sales_release.py) now requires both classes and scans the recording controller in its actual package. The review inventory covers 171 routes. The HOLD proxy permits one API route and [restricted rendering](../../scripts/deployment/sales_release_restricted.py) verifies all eleven approved routes. Templates are sales_release_hold.conf.in and sales_release_restricted.conf.in. Archived assemblies retain their original manifests and files. Use the matching revision for historical verification.
- [x] A failed profile read left provisional authorization in memory. The client closes on invalid profile, identity discrepancy or denied access. Lost preparation responses now retain a single command key bound to one product and cycle in the same mounted session. Cross-session recovery remains separate. [Restricted screen](../../frontend/src/salesRelease/restricted.tsx).
- [x] Nonempty version strings and arbitrary positive renewal amounts previously passed. Check the terms and rights versions, parse all three price versions against the selected plan, require a distinct scheduled version for a changed next price and verify the Seoul calendar date, including end-of-month clamping. Revalidate before accepting. The server remains authoritative for the scheduled future price. Refund preview requires the data envelope, matching receipt date, extras and arithmetic. The test rejects the former 749,250 figure for 999,000 paid and three months at 99,900.

## Injected references

Routing per .claude/config/context-injection-rules.json for CR. The handoff lists Tier 0 core principles, development, documentation, glossary and frontend standards, Tier 1 quality, security, access and version policies, Tier 2 evaluation, React and decision index references. [Web design](WI-20261220-ATS-025-evidence-pack.md) and [prior local evidence](WI-20261220-ATS-033-evidence-pack.md) define the restricted scope.

## Commands and results

- scripts/deployment · python -B -m unittest test_sales_release_restricted test_sales_release passed 15/15. Negative cases cover a missing recording mapping, either absent class and proxy configuration drift.
- frontend · local vitest run src/salesRelease vite.config.test.ts passed 62/62, including proxy drift, invalid identity, duplicate command prevention, stale prices, annual and monthly dates, and refund preview. Local eslint src/salesRelease vite.config.ts and prettier --check src/salesRelease vite.config.ts sales-release/hold.css passed. A final test-only preview assertion passed with the same 62 cases, lint, formatting and npm run typecheck.
- frontend · ATS_SALES_RELEASE_ID=ats-local-11c-20261220 and npm run build:sales-release passed. JavaScript SHA-256 06cfa71a05e157121728c0478dbb095047ed256346f14ade90337fe2cb53a2e2.
- MA separately reported preassembly browser tests with a Node relay and application hash prefix 18fb4c03. Login, playback, annual quote 201 and consent 200, and administrator preview at 375 px succeeded. Wrong and missing proxy mode remained closed. WI037 owns final bundle checks.

## Limits and rollback

No native nginx, live data, remote services, actual payments, real-device or operational tests. Header binding detects configuration errors and does not provide independent authentication. Local fixture timing assumes a correct PC clock. The UI cannot reconcile an uncertain transaction across browser restarts. Keep incompatible builds in HOLD. Stop only disposable tests and retain matching manifests. No active deployment or backup schedule changed.
