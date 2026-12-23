# Evidence Pack · WI-20261220-ATS-063

## Summary

qa-fe reviewed the opt-in buyer journey on Windows, 2026-12-20 KST, main 2076274 plus working changes. The reviewed build uses ats-local-14r-20261220.

## Scope / DoD Check

- [x] Reject inconsistent responses and prevent reissuing uncertain actions in the same workflow.
- [x] Accept the actual local verification link after explicit user action and preserve manual entry.
- [x] Bind both delivered WAVs and their evidence to the selected order and actual synthetic buyer. Preserve the independent ⑬, restricted, HOLD and B2 paths.

## Reference Documents (Tier 0-2)

[Handoff](WI-20261220-ATS-063-handoff.md) with .claude/config/context-injection-rules.json for qa-fe, [approved request](../user/REQ-20261220-ATS-020.md) and previous WI-058 through WI-061 evidence.

| Tier | Injected documents | Purpose |
| --- | --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md | Coding and delivery |
| 1 | docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md | Quality and isolation |
| 2 | docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md | Checkpoints and React |

## Evidence Pointers

- [Client](../../frontend/src/salesRelease/journey.ts) previously accepted arbitrary successful statuses at signup, verification and logout. Require the matching status, response marker, media type and payload. Require the same release and policies before processing. A failed action stops subsequent writes. The next checkout request must still be current after the capability read.
- [Entry](../../frontend/src/salesRelease/journeyEntry.tsx) consumes one UUID link in memory, clears the visible URL before API access and requires an explicit click. Manual entry retains the original registration ID. A fresh link tab establishes that ID from the verified synthetic profile. Both paths tolerate gaps after rolled-back inserts.
- [Checks](../../frontend/src/salesRelease/journey.test.ts) cover fresh and duplicate actions, changing ownership and dropped responses. Both subscription snapshots must match the owner, dates, order, plan and each other. The one expected license and period must match the WAV fixture digest, version, grant and purchase terms. Reject superseded or revoked periods and changed evidence on repeat delivery.
- [Vite](../../frontend/vite.config.ts) and [entry tests](../../frontend/vite.config.test.ts) reject the stale journey identifier. [User summary](../user/WI-20261220-ATS-063-summary.md).

## Commands & Outputs

From frontend using local node_modules/.bin tools.

- Set ATS_SALES_RELEASE_ID to ats-local-14r-20261220 for vite build --mode sales-journey. 32 modules. The intermediate pre-link build index-Dr6h0pDA.js was superseded by index-BQ_OxY9D.js with SHA-256 e43b3f0901383026aa6653e546efc4f8b2360ed21268deebab369f10f038952e.
- tsc -b, eslint src/salesRelease/journey.ts src/salesRelease/journeyEntry.tsx src/salesRelease/journey.test.ts vite.config.ts vite.config.test.ts and prettier --check src/salesRelease/journey* vite.config.ts vite.config.test.ts passed.

## Tests

- vitest run src/salesRelease vite.config.test.ts passed 128 tests in 5 files including the 51 journey cases. The focused 51 were also run first and counted once.
- vitest run src/test/salesQuoteJourney.integration.test.tsx src/test/salesCandidate.test.tsx src/test/b2CheckoutPlayer.integration.test.tsx src/router/TrialSessionBoundary.test.tsx src/api/downloads.test.ts src/pages/auth/EmailVerifyPage.test.tsx src/pages/auth/SignupPage.test.tsx src/pages/subscriber/SalesMemberNotice.test.tsx --maxWorkers=3 passed 85 tests in 8 files.
- Unit tests stub the digest operation. MA independently reported the packaged Chrome run through the mail link with 33 API responses, no HTTP errors or external requests, and passing URL, DOM, storage, referrer and dropped approval response checks. See WI-065 for integration evidence.

## Risks / Rollback

The fixed personal monthly scenario does not support reload-based transaction recovery. Reconcile the isolated database after a dropped response before any new attempt. The test link necessarily enters the owned relay via its initial request. No credential or token persistence was added. Exclude this separate entry and stop the local relay to leave ⑬ and B2 intact. No server access, production change, backup change, provider interaction or Git write in this WI.
