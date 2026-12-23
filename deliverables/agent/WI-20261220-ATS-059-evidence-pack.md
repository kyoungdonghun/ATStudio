# WI-20261220-ATS-059 · Local sales journey web

## Summary

qa-fe, Windows 2026-12-20 KST, main 2076274 plus local work. A separate build pairs a synthetic buyer with the local journey server and retains the previous entries.

## Scope / DoD Check

- [x] Dedicated loopback entry and fixed release identity. Validate the capabilities, paired proxy marker and signup policy versions before requests.
- [x] Existing API types and purchase checks, consent and renewal, local mock approval, subscription query, two in-memory WAV receipts checked against license owner, order and SHA-256.
- [x] Build, local tests, type and style checks.

## Reference Documents (Tier 0-2)

[Packet and injected standards](WI-20261220-ATS-059-handoff.md), [request](../user/REQ-20261220-ATS-019.md), [previous release](WI-20261220-ATS-057-evidence-pack.md).

## Evidence Pointers

[Build](../../frontend/vite.config.ts), [HTML](../../frontend/sales-journey/index.html), [state transitions](../../frontend/src/salesRelease/journeyEntry.tsx), [transport](../../frontend/src/salesRelease/journey.ts), [checks](../../frontend/src/salesRelease/journey.test.ts), [build checks](../../frontend/vite.config.test.ts), [summary](../user/WI-20261220-ATS-059-summary.md).

## Commands & Outputs

From frontend, with the local node_modules/.bin tools and ATS_SALES_RELEASE_ID set to ats-local-14-20261220 for the build.

- vite build --mode sales-journey produced dist-sales-journey with 32 modules, index-B9NPLM3y.js and index-C41dz0-q.css.
- vitest run src/salesRelease vite.config.test.ts passed 89 tests across five files. The initial wrong-owner test lacked the repeated capability response. Corrected the mock and used ES target compatible indexing.
- tsc -b and eslint src/salesRelease/journey*ts* vite.config.ts vite.config.test.ts passed after correcting test indexing and exporting the component. Prettier --check src/salesRelease/journey* vite.config.ts vite.config.test.ts passed after formatting.

## Risks / Rollback

Use the prior separate build to omit this opt-in UI. Credentials and order state are in memory. A failed action stops the workflow for reconciliation. Reloading does not resume a pending transaction. Synthetic personal monthly plan only. No external services, actual billing SDK, real mailbox, customer data or operating schedule involved. WI-061 records packaged runtime verification separately.
