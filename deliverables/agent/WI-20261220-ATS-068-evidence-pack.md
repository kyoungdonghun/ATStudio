# Evidence Pack — WI-20261220-ATS-068

## Summary

On 2026-12-20 KST, qa-fe used local Windows Chrome on main 2076274 with working changes to check the existing pages and their backing MySQL data. [Request](../user/REQ-20261220-ATS-021.md) · [Summary](../user/WI-20261220-ATS-068-summary.md)

## Scope / DoD Check

- [x] Use the existing signup, email verification, login, monthly plan, consent and subscription pages.
- [x] Compare two synthetic WAV transfers, license and history to one paid order. Verify administrator and unrelated account views.
- [x] Check lost browser replies and concurrent delivery of a single confirmation against the mock counters and committed records.

## Reference Documents

The [handoff](WI-20261220-ATS-068-handoff.md) supplies Tier 0 standards, Tier 1 access, security, quality and versioning policy and Tier 2 index and React references for qa-fe under .claude/config/context-injection-rules.json. Prior evidence includes [⑬](WI-20261220-ATS-057-evidence-pack.md), [⑭](WI-20261220-ATS-065-evidence-pack.md) and the [relay](WI-20261220-ATS-067-evidence-pack.md).

## Evidence Pointers

- [Python runner](../../scripts/validation/sales_storefront_browser.py) generates synthetic input and uses a private pipe for the captured verification token, login secrets and expected record identifiers. Each case owns a new fixture. [Database assertions](../../scripts/validation/sales_journey_browser.py) join verified buyer, quote, consent mask 31, renewal, DONE order, active grant, subscription, successful payment and queued success notice.
- [Playwright child](../../scripts/validation/sales_storefront_browser.cjs) uses Chrome and blocks outside requests. Each role uses a new browser context. Synthetic downloads are checked with SHA-256 and removed. No browser profile, payload or screenshot is saved as evidence.
- App 14r JAR SHA-256 5d4d5ccb82a26ce30a8b08b483748b996f8ffaf81ec9cd4bd35256f02d1940ec. The storefront build has 153 served files including index.html and main-D52g6OK5.js with SHA-256 c23fa6f5b2dd59c3153b42dc9e8f62af5145089b19e778ad55af5d383cacb368.

## Commands & Outputs

Use the locally installed Playwright module via PLAYWRIGHT_MODULE with Chrome installed. Reserve loopback 18083 and 18084. No package installation or remote credential is required.

    node --check scripts/validation/sales_storefront_browser.cjs
    python -B scripts/validation/sales_storefront_browser.py lost race
    python -B scripts/validation/sales_storefront_browser.py mail

## Tests

Initial run loaded a stale relay helper before browser startup and failed. The corrected relay passed asset preflight. The 151-file build completed confirmation but did not display the member's active subscription. The 153-file build displayed the active subscription and both downloads succeeded. The first license check timed out because the checker did not open the collapsed period. The corrected test clicks its summary and checks the visible order ID and recording digest.

All three scenarios use explicit email verification after opening the local SMTP link and checking removal of the token from the address. The personal monthly Standard order is 9,900 KRW. The checkout button stays disabled through five checks until all six, including renewal, are selected. The only accepted subscription 403 responses carry NO_ACTIVE_SUBSCRIPTION.

- Mail flow verified the active subscription, track detail download, history redownload, license code, order and digest. An unrelated buyer saw an empty list and HTTP 404 for direct license access. Administrator payment orders displayed the same DONE order, buyer and amount. Searching the buyer on the license screen returned the same user, license and track. The final database assertions found one license, one period and one download record.
- Lost reply received HTTP 200 upstream and aborted delivery to Chrome. Race forwarded one confirmation twice concurrently and observed HTTP 400 and 200 before aborting browser delivery. Both cases read the order outcome and displayed the active subscription without another confirmation. Each database and mock showed one charge, one active subscription, one pending payment message and no licenses or downloads.

## Risks / Rollback

This is a local personal monthly scenario using synthetic billing and SMTP. No merchant TEST or LIVE traffic, external mail delivery, native nginx, operating data, backup changes or Git writes. Renewal, annual and refund flows are outside this check. Invalid token rejection remains separate [⑭ API evidence](WI-20261220-ATS-064-evidence-pack.md). Exit disposes the owned fixture and relay.
