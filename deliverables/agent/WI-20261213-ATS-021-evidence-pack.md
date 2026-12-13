# Evidence Pack: WI-20261213-ATS-021

## Summary

On 2026-12-13 KST, qa-integ completed all four local B2 monthly/annual browser combinations for REQ-20261213-ATS-004. This evidence concerns the candidate in the working tree at main 0d2299e.

## Scope / DoD Check

- [x] Reused the WI020 frontend via the identical WI013 asset tree. Checked 751 compiled main classes and the B2 marker against the WI020 JAR before browser execution.
- [x] Fresh H2 MySQL-mode fixtures, offline Gradle and installed Chrome. Anonymous captures only in the public-preview directory. No server, external mail or real payment operations.
- [x] Covered missing age confirmation, stale terms, incomplete checkout confirmation, missing and expired entitlement, withdrawal and rejoin. Prior records remain unchanged.

## Reference Documents (Tier 0-2)

Injected pointers per deliverables/agent/WI-20261213-ATS-021-handoff.md and .claude/config/context-injection-rules.json, qa-integ.

| Tier | Sources | Purpose |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Project and evidence conventions |
| 1 | docs/policies/{security-policy,quality-gates,access-control-policy}.md | Local-only isolation and test boundaries |
| 2 | docs/index.md, docs/ui, docs/design, docs/standards/{frontend-standards,evidence-pack-standard}.md, REQ-20261213-ATS-004, WI-20261212-ATS-014 and WI-20261212-ATS-020 evidence | Candidate identity and lifecycle fixture |

## Evidence Pointers

New summary and evidence for this WI only. Isolated helper and scratch results live under build/WI-20261213-ATS-021/. Preserve raw fixture files locally only. Do not share authenticated screens, tokens, per-user receipts or logs. Only public-preview/{desktop,mobile}-{home,signup}.png are unauthenticated originals. Signup was captured before filling any fields. The full-page signup capture includes a fixed player at the viewport edge.

- Candidate frontend tree SHA-256 6042410106bcc10330e475669315b9291acdc5abdbe07d16eec15d261ab0c903 (152 files, sorted paths, lowercase hash, two spaces, relative POSIX path and LF per line).
- Candidate JAR SHA-256 ba55fa39ef11404673ce8e7d9067e807206e58d029fd10c8efde86ad8d8e9f75. The browser exercised the Spring fixture, not an installed JAR.
- Original SalesBrowserFixtureTest.java SHA-256 344b871b7d8d079224e941eb28cda4bf9bc477f403f334f79d13c0d87e6784da. Browser script scripts/validation/feature-trial/sales-browser-journey.cjs SHA-256 052e8fd05b46e9e2b62bada3e7e83694d3b7b8b037d829bd08b8c831eea5efa1. Local selling-preview.mjs SHA-256 681ae9dbfef1f6915622eb33e2f14c32d1b8a931381e1ca2fa0ab7e5420010a6.

## Commands & Outputs

Run from repository root with 19412 and 19413 free. Each run uses its own Gradle output, project cache and fixture workspace. run.py selects only SalesBrowserFixtureTest and SyntheticAudioFixtures, invokes gradlew.bat --offline --max-workers=2 -Pb2Test=true bootJar test --rerun --tests *SalesBrowserFixtureTest, starts the preview on loopback, runs the staged browser checks, sends the fixture stop marker and verifies disposal. Raw receipts are under each stamp in build/WI-20261212-ATS-014/<stamp>/run, nested inside the new workspace.

- python -I -B -S build/WI-20261213-ATS-021/run.py normal swapped
- Helper SHA-256 95d2c40b0044a70844ab2fdf09b59b6b0b6f967046d85437b61058605e52acba

| Synthetic run | Desktop 1440×900 | Touch 390×844 | Spring receipts |
|---|---|---|---|
| b2-20261213012224 | monthly | annual | PASS |
| b2-20261213012407 | annual | monthly | PASS |

## Tests

All four journeys passed signup, verification, sign-in, renewed consent, terms preview, cancellation instructions, date display, all five required acknowledgments, stub approval, internal-only channel notice, verified first download and same-license repeat after renewal cancellation. The 2,502-byte file matched the source digest. Each journey rejected download before entitlement and after forced expiry. The former identity had zero matches across 14 checked tables after withdrawal. Rejoining required new verification and a new account ID without prior entitlement, license or billing history.

Each pair recorded two simulated charges, no additional charge, two simulated key revocations, four verification messages, two payment notices and two cancellation notices. External sends were zero. There were no HTTP 5xx responses. HTTP 403 occurred on entitlement lookups and blocked downloads. The second mobile review also saw one denied likes read during stale consent followed by successful reads after review.

The homepage fixture held 210 active tracks, 40 tags and zero albums. Both empty album requests returned 200. Six track links and tag expansion from eight to ten and back were exercised. Browser routes blocked the external font CDN, so screenshots can show fallback fonts. The payment SDK was fulfilled by the local script.

## Separate library check

The first supplementary attempts b2-20261213012548 and b2-20261213012801 both reached like creation (201) and playlist lookup (200). They timed out looking for the new-list button. An auxiliary diagnostic b2-20261213013009 failed to parse its temporary JavaScript and supplied no browser evidence. No failed attempts are counted as successes.

PaymentCommandTransactionService.java:617 creates a default playlist via PlaylistService.java:294. The unmodified WI014 fixture allows only one playlist, so the default fills its capacity. PlaylistListPage.tsx:165 only enables creation below the limit. The isolated test copy in libsrc3 uses maxPlaylists(3), matching the personal STANDARD baseline in src/main/resources/seed.sql. It keeps all other synthetic limits and the existing candidate. Extra JDBC checks require likes, playlist_tracks and playlists to be empty immediately after each withdrawal and after the rejoined accounts are present.

- python -I -B -S build/WI-20261213-ATS-021/library3.py
- This helper derives from library.py and run.py in this WI only. Its SHA-256 is 1c105692d2824cf478fac902925a83884950c7ea2e92ac15ba807830a6df3b07.

Run b2-20261213013115 passed on desktop monthly and mobile annual. Each account started with exactly the default playlist and a 1/3 indicator. Likes, second playlist creation and adding one track each returned 201. The liked state survived navigation, the playlist detail matched the expected track before and after reload, and the likes API returned that track only. Both withdrawals and both fresh accounts passed the three additional empty-table assertions. The Spring test and both browser receipts passed. This checks added library behavior in two combinations only.

## Risks / Rollback

All completed fixtures released ports 19412 and 19413. Prior work and deployed services were untouched. Do not use this rehearsal as proof of a physical phone, real membership, provider callback, actual album layout, restored backup, deployed runtime or production acceptance. The synthetic fixture had no real identity or deployed catalog. No service rollback applies. Preserve the prior evidence and failed attempts. To retire the test, stop using this WI's local helpers. No dependent WI is listed in the handoff.
