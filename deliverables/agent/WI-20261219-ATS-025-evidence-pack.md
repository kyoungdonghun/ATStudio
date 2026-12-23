# Evidence Pack: WI-20261219-ATS-025

## Summary

On 2026-12-19 KST, qa-fe independently reproduced and corrected isolation and read-only presentation problems in the local sales candidate. [User summary](../user/WI-20261219-ATS-025-summary.md).

## Scope / DoD Check

- [x] Check WI022 changes against member routes, UI state, request dispatch and candidate serving configuration.
- [x] Reproduce observed gaps, repair within frontend scope and retest with synthetic fixtures.
- [x] Preserve B2 behavior in focused regressions and document independent backend and proxy responsibilities.
- [x] Do not modify the deployed site, user data, schedules, external services or Git history.

## Reference Documents (Tier 0-2)

The [qa-fe handoff](WI-20261219-ATS-025-handoff.md) provides the input set under `.claude/config/context-injection-rules.json`.

| Tier | Documents | Use |
| --- | --- | --- |
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` | Scope, coding, traceability and terminology |
| 1 | `docs/policies/{security-policy,quality-gates}.md` | Boundaries and checks |
| 2 | [REQ010](../user/REQ-20261219-ATS-010.md), [REQ009](../user/REQ-20261219-ATS-009.md), [WI020](../user/WI-20261219-ATS-020-summary.md), [WI021](WI-20261219-ATS-021-evidence-pack.md), [WI022](WI-20261219-ATS-022-evidence-pack.md), [WI023](WI-20261219-ATS-023-evidence-pack.md) | Review mandate and prior work |
| 2 | `docs/index.md`, `docs/ui/atstudio-front-list.md`, `docs/ui/`, `docs/design/`, `frontend/src`, `src/main`, `scripts/deployment` | Decision entry, routes and adjacent boundaries |
| 2 | REQ-20261104-ATS-002, REQ-20261212-ATS-001/002, REQ-20261213-ATS-019, WI-20261213-ATS-130 | Historical context supplied in handoff |

## Evidence Pointers

Base `main` at `207627434fa350a8908f9d4eb02d1115a9ce9496` plus the local worktree. Paths below are relative to `frontend/`.

| Reproduction and finding | Correction and evidence |
| --- | --- |
| Inspect the Vite config for candidate mode. The previous proxy led to the ordinary app and shared the standard dev/preview origins. | `vite.config.ts`, `vite.config.test.ts`, `package.json` use dedicated loopback dev 15173 and preview 14173 ports and target 18082 for API and upload reads. Conflicting candidate and public settings and malformed download flags fail configuration. |
| Seed ordinary account and player state then switch modes. The wrapper read the ordinary entries. | `src/utils/safeStorage.ts`, `src/test/salesCandidate.test.tsx` isolate these keys in namespaced session storage and exercise credential removal without altering ordinary storage. |
| Direct route selection mounted held pages. Calling the API client with a synthetic adapter still dispatched specific payment, verification and download GETs. | `src/router/index.tsx` gates marketing unsubscribe, playlist edit, new question and admin payments. `src/api/client.ts` holds these sensitive reads before adapter dispatch. The track download check also follows the ordinary independent pause flag. `src/test/salesCandidate.test.tsx` checks route selection, dispatch and catalog batch access. |
| A revision request displayed a document picker. An exported channel suggested external handling and offered editing. | `src/pages/subscriber/{CompanyCertStatusPage,WhitelistChannelPage}.tsx`, both corresponding tests and `src/config/whitelistCopy.ts` preserve readable state, distinguish CSV generation and hide collection/editing in candidate mode. |
| Candidate member and album pages offered changes that could not be saved. | Read-only controls in `src/pages/subscriber/{ProfilePage,QuestionListPage,QuestionDetailPage,LikeListPage,PlaylistListPage,PlaylistDetailPage}.tsx` and `src/pages/public/{AlbumDetailPage,AlbumListImagePage,AlbumListPage}.tsx`. |

## Commands & Outputs

Run from `frontend/` using local dependencies.

- `npm run build:sales-candidate` passed. Initial TS2322 on a test teardown returning Vitest utilities was corrected with a block callback. Entry `dist-sales-candidate/assets/index-BzSuuhYV.js` SHA-256 `945B912F6F80BA40E77B0166034C7701E01CDF9ACE1EA3BDC3801C2C17B96FA5` identifies the entry chunk only.
- `npm run typecheck`, local `eslint --max-warnings 0` and `prettier --check` on 20 TS/TSX paths above, and root `git diff --check -- frontend` passed. After adding CLI and malformed flag assertions, Vite test formatting, lint and typecheck were checked again.

## Tests

1. Initial red run of `npm test -- salesCandidate.test vite.config CompanyCertStatusPage.test WhitelistChannelPage.test` produced 9 failures and 81 passes.
2. Focused candidate, B2 checkout/player, login, ordinary and member regressions passed in 31 files, 711 tests. Run `npm test -- salesCandidate.test ProfilePage.test SubscriptionPlanPage.test router/index.test TrackRow.test MainLayout.test PlayerBar.test SignupPage.test TrackDetailPage.test HomePage.test LicenseListPage.test DownloadHistoryPage.test b2CheckoutPlayer.integration api/client.test LoginPage.test SubscriptionManagePage.test SubscriptionPaymentPage.test vite.config CompanyCertStatusPage.test WhitelistChannelPage.test QuestionListPage.test QuestionDetailPage.test PlaylistListPage.test PlaylistDetailPage.test LikeListPage.test AlbumDetailPage.test AlbumListPage.test AlbumListImagePage.test safeStorage.test authStore.test --maxWorkers=3`.
3. Additional assertions for the CLI mode, conflicting B2 mode, ports and invalid pause flag passed in `npm test -- vite.config.test --maxWorkers=2` (11 tests, overlapping the broader set).

## Integrated smoke

The MA separately reported an isolated Chrome pass on 2026-12-19 KST with the candidate JAR (SHA-256 prefix `faa7bc469d8858`), `index-BzSuuhYV.js`, Vite preview 14173, app 18082 and temporary synthetic MySQL. The initial isolated browser launch closed, and an overbroad signup selector then included the header search form. The MA corrected the launcher and scoped the signup form assertion to main content before confirming both viewports.

At 1366×850 and 390×850, Chrome logged in as the synthetic member, checked four consent controls and absence of a signup form, expanded withdrawal information and confirmed checkout, success and failure routes were held. The synthetic 64-second MP3 returned HTTP 206 and playback time advanced after seeking to 42 seconds. No download controls, unexpected writes, UI-path 4xx/5xx responses, JavaScript errors or horizontal overflow were observed. The CDN font request was intentionally blocked. The MA confirmed temporary cleanup. The narrow viewport is browser emulation.

## Risks / Rollback

These UI checks cover the listed routes and fixtures. Backend and proxy rules remain necessary for direct requests. No production, provider, payment, backup, schedule or legal acceptance was performed. The local preview is for isolated verification. For rollback, stop the candidate preview, reverse only the WI025 frontend hunks, retain the WI022 baseline and unrelated work, rebuild the candidate locally and repeat the targeted checks before use. No production rollback is involved.
