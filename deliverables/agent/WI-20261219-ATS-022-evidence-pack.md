# WI-20261219-ATS-022 · Local sales candidate UI

## Summary

2026-12-19 KST, qa-fe, main 2076274 plus local changes. Separate read-only sales candidate and focused regression checks completed.

## Scope / DoD Check

- [x] Dedicated build, independent audio hold, held callbacks and enrollment, read-only member profile.
- [x] Verify preview reset, denied writes, B2 player refresh and ordinary controls.

## Reference Documents

[Handoff](WI-20261219-ATS-022-handoff.md) Tier 0–2 context, [approved scope](../user/REQ-20261219-ATS-009.md), [UI audit](../user/WI-20261219-ATS-017-summary.md), [sales inventory](../user/WI-20261219-ATS-020-summary.md).

## Evidence Pointers

Frontend package.json and vite.config.ts isolate sales-candidate output. Under frontend/src, config/appMode.ts enforces both rehearsal holds and ordinary VITE_AUDIO_DOWNLOADS_PAUSED=true. api/client.ts rejects writes beyond login/logout/refresh and catalog batch reads. router/index.tsx shields callbacks, account and subscription mutations. SignupPage.tsx renders version-keyed policy preview without a form. LoginPage.tsx hides OAuth. ProfilePage.tsx prevents editing and shows withdrawal information. HomePage, SubscriptionPlanPage, TrackDetailPage, TrackRow, MainLayout and PlayerBar reflect the candidate hold. No payment SDK call or external identity redirect is needed. Existing external font references remain.

## Commands and Outputs

From frontend, npm run typecheck and npm run build:sales-candidate passed, output dist-sales-candidate/assets/index-DNUSFxsE.js. Changed TypeScript files passed ESLint with zero warnings and Prettier check. The existing redundant regex escape in vite.config.ts was removed during lint. Git diff whitespace check passed.

## Tests

Run npm test -- salesCandidate.test ProfilePage.test SubscriptionPlanPage.test router/index.test TrackRow.test MainLayout.test PlayerBar.test SignupPage.test TrackDetailPage.test HomePage.test LicenseListPage.test DownloadHistoryPage.test b2CheckoutPlayer.integration api/client.test LoginPage.test SubscriptionManagePage.test SubscriptionPaymentPage.test vite.config --maxWorkers=3. Final 551/551 tests across 21 files passed.

Initial run exposed a cached route module in the new test and four historical B2 expectations of a visible download after the hold. Reset the route module before importing. Updated three checkout expectations to observe the user subscription re-read and hidden download. Added a positive B2 full-player control transition and account switch check. Kept the positive download transition under ordinary unlocked mode. Player integration 8/8 passed.

MA reported synthetic local Chrome at 1366×850 and 390×850 for index-DNUSFxsE.js. Six paths each covered signup preview, profile withdrawal disclosure, checkout and both returns, and track 42 playback of an eight-second WAV. HTTP 206 and progress beyond 5.34 seconds after seeking to five seconds on both. Zero download controls, overflow, runtime errors, write requests or Toss calls. External font blocked.

## Risks / Rollback

Only a local candidate. Some write affordances outside the reviewed screens may remain visible and receive the read-only warning. UI restrictions require matching server and proxy controls. No approved final policies, physical handset, production deployment, mail or real transaction tested. Keep existing B2 output and schedules unchanged. Discard the isolated candidate for rollback.
