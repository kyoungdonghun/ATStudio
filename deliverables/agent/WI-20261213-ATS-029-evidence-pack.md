# Evidence Pack: WI-20261213-ATS-029

## Summary

On 2026-12-13 KST, qa-integ independently assembled and checked the corrected local B2 candidate in REQ-20261213-ATS-004. The working tree was on main at 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 with existing changes. The candidate is identified by bytes below, not by the commit alone.

## Scope / DoD Check

- [x] Matched all 153 WI020 paths and bytes before staging. Preserved the old candidate, test cases and deployment pins.
- [x] Only PlaylistService.class differs among 1,035 uncompressed JAR entries. All 152 UI files are unchanged.
- [x] Tested successful, missing, stale, conflicting and failed identity checks. Browser and database evidence is local and synthetic.

## Reference Documents (Tier 0-2)

Injected pointers per WI-20261213-ATS-029-handoff.md and .claude/config/context-injection-rules.json, qa-integ.

| Tier | Sources | Purpose |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope, test and documentation conventions |
| 1 | docs/policies/{security-policy,quality-gates,access-control-policy}.md | Local isolation, verification and privacy |
| 2 | docs/index.md, docs/ui, docs/design, docs/standards/{frontend-standards,evidence-pack-standard}.md, REQ-20261213-ATS-004, WI-20261212-ATS-020 and WI-20261213-ATS-021, 026, 028 | Candidate source, browser fixture, previous finding and fix |

## Evidence Pointers

Only new WI029 evidence, summary and the ignored build/WI-20261213-ATS-029 directory were written for this WI. Candidate bytes are under candidate/backend and candidate/frontend. SHA256SUMS, helpers, fixture data and reports remain outside the candidate. Never expose the parent directory or bundle the fixture outputs.

| SHA-256 input | Digest |
|---|---|
| New candidate inventory over 153 paths | 6c576385fe333a59d43a96a49856732e620c1b41d1fa0f596c06b0393fb661f1 |
| WI028 jar/libs/ATStudio-0.0.1-SNAPSHOT-b2-test.jar and new candidate/backend copy | bb81652fbfc09fecc6a142a6bc54742f1b8786a5f8506254b22c24e209eb42f2 |
| Old WI020 inventory | 91476bd94b8a05fd8c316bb750471700864e3741b8bff4f665e8ba8d499930d6 |
| Old WI020 JAR | ba55fa39ef11404673ce8e7d9067e807206e58d029fd10c8efde86ad8d8e9f75 |
| Frontend tree in WI013, WI020 and WI029 | 6042410106bcc10330e475669315b9291acdc5abdbe07d16eec15d261ab0c903 |
| Old PlaylistService.class | ccf9381b14d9dfb7e054ccfbb4c9c47b9f2015e4a37a1edb69619b75c06f0226 |
| New PlaylistService.class | 25fd7559bde92d07f3b77f6b1027a8f8230b7b0f5a1ce7baffc69d0870e2b034 |
| PlaylistService.java | 048747757e444aa1dc31924be8921c4134fafaea72488209e893711efc23bd14 |
| PaymentCommandTransactionService.java | fad6f984f55cc5aac55a4320f1f50025bc3ae91276fab039ff04d9af35dd671c |
| check.py | ce8bb7a2fb1935e8e6c98433cf975d975bfa9b4a5f3f529a1486fb0d9cfdd43c |
| test_check.py | fe5554221da7b2f3e9c4ec27a8dccf66a76396d2390b917e868e1904fcc3975b |
| stage.py | 3662941d7dad8db89054623eee7a729aca9084be3bbc2afea99859cc890ffdf1 |
| run.py | a1372f55f95ac07a236fdd3ba432d6e65161da72e948857cd969a874692708e2 |

Inventory rows use lowercase hash, two spaces, relative POSIX path and LF, sorted by path. The new list equals the previous inventory with exactly the JAR hash replaced. The JAR passed CRC, name-set and byte checks including 751 application classes, B2 marker, default and acceptance configuration, schema.sql, seed.sql and every nested library. No extra application resource, test fixture class, FixedTrack221 class or checked private file suffix was present. This is a bounded comparison to the known baseline.

## Commands & Outputs

Read-only baseline inspection used python -I -B scripts/validation/verify_b2_wi020.py after verifying the helper SHA-256 dee672eebd9b668c4736553bd9f4145952d85370bc86aaff203dbe627a700931. Verified 153 files, 751 classes, 151 uniquely matched assets. The one-time WI029 steps were check.py ui, check.py build with the WI028 digest, then stage.py. These refuse to overwrite. Repeat only the commands below from the repository root with ports 19412 and 19413 free.

~~~powershell
python -I -B -S build/WI-20261213-ATS-029/check.py check bb81652fbfc09fecc6a142a6bc54742f1b8786a5f8506254b22c24e209eb42f2
python -I -B -S build/WI-20261213-ATS-029/test_check.py
python -I -B -S build/WI-20261213-ATS-029/run.py normal swapped
~~~

## Tests

Eight integrity tests passed in test-check.log. Positive candidate and inventory checks, plus rejection of a missing file, wrong digest, unchanged earlier JAR, conflicting schema bytes, missing B2 marker and failed CRC. The last three negatives were simulated in memory. The old artifacts were not mutated.

WI021 library3.cjs and libsrc3/{SalesBrowserFixtureTest,SyntheticAudioFixtures}.java were copied with exact pins in stage.py. The harness checks the compiled classes against the WI028 JAR and the WI013 preview assets against the identical candidate. Each pair uses a fresh Gradle project cache, test working directory and Spring fixture in H2 MySQL mode. The test environment uses a synthetic STANDARD plan with three playlist slots, preview edge restricted to loopback, synthetic provider callback and mock mail. The browser uses local Chrome with the external font CDN blocked. Each run records gradle.log and nested build/WI-20261212-ATS-014/<stamp>/{desktop,mobile,run} under its own stamp. Keep raw fixture data private.

The original WI021 failed attempts at a one-slot fixture remain in that WI. This rerun used its subsequent successful three-slot library harness for every combination. It checks the default playlist, the visible 1/3 capacity indicator, creation of a second list, insertion of a track, reloaded detail, liked state, verified original downloads and matching repeat license after renewal cancellation. It denies downloads before entitlement and after forced expiry. It asserts prior-user data removal in 14 tables and zero likes, playlists or playlist tracks in the isolated fixture after each withdrawal and after rejoining. It verifies no prior rights are inherited.

The returning subscriber regression belongs to WI026 and WI028. Its scenario preserves the same account after subscription expiry. The browser scenario here instead validates fresh subscriptions and new accounts after withdrawal. It does not perform a paid repurchase by the same user. None of these tests cleans pre-existing duplicate lists or changes any existing media.

The separate read-only review command checks both rebuilt JARs against the full candidate digest, Spring XML, successful and denied API statuses and released ports. SHA-256 of verify_runs.py is aaf32fb4639d24a503e249b0fc34db3d02948f31a0a25d2c398fccfe81fcd978.

~~~powershell
python -I -B -S build/WI-20261213-ATS-029/verify_runs.py b2-20261213013729 b2-20261213013931
~~~

| Run | Desktop 1440×900 | Touch 390×844 | Result |
|---|---|---|---|
| b2-20261213013729 | monthly | annual | PASS |
| b2-20261213013931 | annual | monthly | PASS |

Both first attempts passed. Both separately rebuilt full JARs matched WI028. Both Spring XML reports showed one successful fixture and no skips. Four browser journeys each recorded like creation, playlist creation and song insertion with HTTP 201, two matching detail requests with HTTP 200 and a visible song on reload. Download statuses were 403, 200, 200, 403 in each journey. No 5xx occurred. Each account withdrawal returned 204. All three added library tables were empty after withdrawal and after rejoining. The two accounts in each run had distinct license fingerprints.

Each pair produced two simulated charge events, zero additional charges, four verification notices, two purchase and two cancellation notices, two simulated key revocations and zero external sends. Rechecking the catalog passed. Both listeners on 19412 and 19413 were released.

## Risks / Rollback

This local fixture exercised the matched compiled classes, not an installed service. No real phone, VPS, deployed DB, actual email, provider, negotiated plans, physical recovery point or operational conversion was tested. WI020 remains intact, with previous deployment tools still pinned to their previous versions. No rollback on any system is required. Withhold the new directory if a later check fails. Keep scratch logs local. No dependent WI is listed on the handoff.
