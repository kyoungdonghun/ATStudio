# WI-20261212-ATS-014 · B2 browser and Spring integration

2026-12-12 KST · qa-integ · local Windows · main at 0d2299e plus the working changes. [REQ](../user/REQ-20261212-ATS-002.md) · [handoff](WI-20261212-ATS-014-handoff.md) · [summary](../user/WI-20261212-ATS-014-summary.md).

## Scope

- [x] Test the packaged B2 marker and final B2 UI with real browser interactions, Spring services and local synthetic data. Check reconsent, entitlement boundaries, withdrawal and a fresh signup.
- [x] Compare the compiled application classes with the companion JAR. Distinguish the isolated test classpath from direct JAR startup, MySQL and provider checks.
- [x] Tier 0 standards, Tier 1 security and quality gates, Tier 2 docs/index.md, REQ002, WI010 acceptance matrix, WI004/WI008 and the WI011–013 and WI017 integration contracts.

The changes are in src/test/java/com/atstudio/atstudio/security/SalesBrowserFixtureTest.java and scripts/validation/feature-trial/{selling-preview.mjs,sales-browser-journey.cjs}. New lifecycle behavior is opt-in. Build outputs and private synthetic test state remain ignored.

## Reproduction

1. Use a new local build/WI-20261212-ATS-014/b2-YYYYMMDDHHmmss for each two-view run. Set ATSTUDIO_B2_QA_RUN to the final directory name, ATSTUDIO_BROWSER_FIXTURE=local-only, ATSTUDIO_TRIAL_LIFECYCLE=yes and ATSTUDIO_B2_CATALOG=yes. The first final run has a qa.gradle init file selecting the fixture and SyntheticAudioFixtures, directing the build to its own gradle directory and prepending src/b2Test/resources to the test classpath. Reuse that isolated build for the swapped run.
2. Run gradlew.bat --project-cache-dir <first>/project-cache -I <first>/qa.gradle --offline --max-workers=2 -Pb2Test=true bootJar test --rerun --tests "*SalesBrowserFixtureTest". The fixture starts Spring on 127.0.0.1:19412, H2 in MySQL mode, the manual trial schema and its own new exclusion ledger. The marker and production classes match the B2 artifact. The HTTP process is the JUnit fixture with test resources, synthetic policy text, local mail and payment doubles. No production configuration is required.
3. Start node scripts/validation/feature-trial/selling-preview.mjs on 127.0.0.1:19413. Use the local Playwright module and Chrome binary with node scripts/validation/feature-trial/sales-browser-journey.cjs desktop signup and then mobile signup. Use ATSTUDIO_B2_SWAP_CYCLES=yes for the second run. The SDK request uses a local stub. The external font request is blocked. No provider credentials or live connection are used.
4. Verify separate browser-receipt.json files, distinct license fingerprints within each pair and both expiry markers before writing the empty run/stop signal. End only this preview. Require the Gradle fixture to finish normally and check run/{receipt,lifecycle,mail}.json. Do not publish raw test state or credentials.

## Results

| Final fixture | Desktop Chrome 1440 × 900 | Chrome mobile viewport 390 × 844 | Server checks |
|---|---|---|---|
| b2-20261212175706 | Monthly | Annual | PASS |
| b2-20261212180122 | Annual | Monthly | PASS |

- UI build/WI-20261212-ATS-013/b2-verified contains 152 files. SHA-256 of the UTF-8 file manifest is 6042410106bcc10330e475669315b9291acdc5abdbe07d16eec15d261ab0c903. Each entry is lowercase SHA-256, two spaces, POSIX relative path and LF sorted by path.
- Classifier JAR SHA-256 ba55fa39ef11404673ce8e7d9067e807206e58d029fd10c8efde86ad8d8e9f75 matches the WI011 startup candidate. All 751 compiled main classes and the B2 resource match the JAR entries byte-for-byte. No 221 maintenance classes were included.
- Each visit starts at an anonymous home with 210 synthetic active tracks, 40 tags and zero albums. Verify trial notices, age rejection, required consents and optional marketing. After signup, verification and login, the fixture makes the accepted terms version stale. Restoring the session exposes review. Acceptance returns 200 with marketing off. An initial mobile opt-in becomes an opt-out. The member channel notice confirms internal use only.
- Download returns 403 before entitlement. Confirm all five checkout clauses, prepare 201, local confirmation 200, first download 200, automatic renewal cancellation 204, same-license redownload 200, synthetic expiry then download 403. The test MP3 is 2,502 bytes. History is readable after expiry. GET /api/user-subscriptions/me may return 403 without a current entitlement. No 5xx occurred. Prices, plan data and expiry transitions are synthetic.
- DELETE /api/users/me returns 204. Before reusing the same profile fields, verify zero rows for the prior user in 14 tables, including raw users, trial membership, agreement, orders, payments, grant, license, downloads, consents, marketing, notice queue, campaign recipients and two token stores. A new signup with the same identity fields must be separately verified, have a different ID, no inherited grant, agreement, payment, license, download, marketing choice or queued send. Recheck protected catalog and media.
- Each final pair recorded two simulated charges, zero additional charges, two simulated billing key revocations, four verification messages, two purchase notices and two cancellation notices with zero external sends. Both Spring runs ended successfully. Earlier runs b2-20261212174734 and b2-20261212175453 were intermediate checks and are excluded from the four final combinations.

## Boundaries and rollback

The browser fixture induces a stale version on new signups. It does not enroll real pilot members. See WI011 for the synthetic 30-member cohort, prior JWTs and expiry boundary, WI012 for MySQL erasure and restoration, WI017 for workers, and WI015 for independent review. A mobile viewport does not certify a physical phone. No live API, mail, payment, operational backup, deployment, real identity or change to track 221 was involved. Both loopback listeners stopped. To withdraw this test, revert only the lifecycle fixture and runner changes and retain earlier evidence and all unrelated working changes.
