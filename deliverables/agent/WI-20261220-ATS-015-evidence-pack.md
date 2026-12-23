---
version: 1.0
last_updated: 2026-12-20
project: ATS
owner: se
category: evidence-pack
status: stable
related_wi: WI-20261220-ATS-015
---

# Evidence Pack for WI-20261220-ATS-015

## Change summary

The local sales preview now refuses trial membership, pending file cleanup and any noninitial trial control during application startup. Windows, local main `207627434fa350a8908f9d4eb02d1115a9ce9496` with shared working changes, 2026-12-20 KST.

## Scope and completion checks

- [x] Trace the mixed-schema login and add a read-only startup check in the candidate source set.
- [x] Preserve the archive pin, reproduce the rejection on disposable MySQL and verify both clean startup modes.
- [x] Keep ordinary and B2 entry points, migration, provider activity and existing data outside this change.

## Reference documents

[Approval](../user/REQ-20261220-ATS-005.md), [handoff with injected paths](WI-20261220-ATS-015-handoff.md), [Korean summary](../user/WI-20261220-ATS-015-summary.md). Role se, backend and validation under `.claude/config/context-injection-rules.json`.

| Tier | Injected references | Purpose |
| --- | --- | --- |
| 0 | Core principles, development and documentation standards, glossary and evidence pack standard | Source isolation, test and evidence conventions |
| 1 | Security, quality gates and access control policies | Local authority and handling of temporary credentials |
| 2 | Evaluation template, docs/index.md, WI-20261220-ATS-003 through 006, API specification, UI and frontend standards, React guide | Earlier candidate and checkout boundaries. UI inputs are context only |

Additional context includes the [inventory](WI-20261219-ATS-019-evidence-pack.md), [cutover plan](WI-20261219-ATS-020-evidence-pack.md), [earlier candidate run](WI-20261220-ATS-007-evidence-pack.md), [closure rehearsal](WI-20261220-ATS-010-evidence-pack.md) and [isolation review](WI-20261220-ATS-011-evidence-pack.md).

## Evidence pointers

- **Before**. At 00:54 KST the MA added one synthetic SIGNUP membership for user 3 after `seed_paid_period` in a temporary 62-table fixture. The previous archive `76f90a165db5b7aaf86da40e373543b22bf30be53ab58d1cd1a3e4fe633eb778` started in default hold. Login succeeded and the profile returned that user ID. The configuration check validated the fixture connection and paths. The preview explicitly permits login. Neither check read the B2 roster.
- **Startup**. `src/salesCandidate/java/com/atstudio/atstudio/config/SalesCandidate.java`, `initialize` and `FreshTrialState`. An explicitly eager singleton uses the application's JdbcTemplate during context refresh. One SELECT requires exactly one control row, ID 1, NULL closure, an exact 64-character zero head, no members and no queued files. SQL errors propagate. The default control comes from `src/main/resources/schema.sql` lines 1296–1337. No cleanup or automatic reset occurs here. `build.gradle` lines 157–191 isolate the initializer in the opt-in executable archive.
- **Tests**. `src/salesCandidateTest/java/com/atstudio/atstudio/config/SalesCandidateTest.java`, `preparePreview` and `refuseTrialResidueBeforeServingRequests`. A private H2 connection tests an existing member, pending file, closed control, nonzero, short or NULL head, wrong ID, extra control and missing control row. Each refresh must fail with the guard's specific cause. The two clean MVC tests run the same initializer against a fresh control.
- **Rehearsal**. `scripts/validation/sales_candidate_loopback.py`, `financial_state`, `check_mixed_startup` and `main`. The copied JAR is checked before extracting SQL or launching Java. The temporary mixed child receives no login request. Its nonzero exit and exact exception are required. TCP probes and the server start messages check for premature availability. The helper compares watched rows including all three trial tables, removes only its new synthetic membership and compares the clean baseline again. Source file hashes are checked after each child.

## Reproduction and results

1. MA built with Gradle `-PsalesCandidate=true prepareSalesCandidate` under the existing settings gate and reported matching compiled bytes for four changed B2 classes, two candidate classes and four SQL inputs. The se independently checked the archive digest with `Get-FileHash`, its manifest start class, candidate marker, absence of the B2 marker and the guard class. The reviewed SHA-256 is `4114bd9a696655400a0f7ef003da864a8c6abe058c686f9372199f04828fcbe3`.
2. From the repository root run `python -B -u scripts/validation/sales_candidate_loopback.py` on Windows with port 18082 free, local JDK 17, MySQL 8 and the fixture FFmpeg. At 01:03 KST se observed exit 0, PASS and CLEAN. At 01:04 KST `Get-NetTCPConnection` showed zero listeners there. Temporary app logs and generated secrets stayed inside the disposable directory.

| Check | Observed on the pinned executable and isolated MySQL |
| --- | --- |
| Residual member and default hold | Specific fresh-state exception, nonzero exit, no successful TCP probe or server start message. Watched rows and the four audio hashes stayed unchanged. |
| Clean trial state, original delivery enabled | Two matching WAV responses produced one license UUID, one period, one download row and four of five remaining downloads. An incorrect recording digest returned 404 with no persistent delivery changes. |
| Clean trial state, default hold after restart | All 12 authenticated GET and HEAD original requests returned 403. Owner proof and history persisted. Two other accounts had no personal history and received 404 for the owner's license. Guest and all three accounts received matching MP3s and 206 ranges. |
| Payment gate across both clean modes | All 18 prepare, consent and confirm requests returned 403. Watched records matched after each group. |

At 01:04 KST the MA reported 866 passes across 84 XML suites, zero failures, errors or skips with targeted `gradlew.bat --offline --no-configuration-cache -PsalesCandidate=true prepareSalesCandidate test` filters for the candidate, B2 trial, payments, billing, entitlements, licenses, refunds, mail, playlists, whitelist and related paths. At 01:05 KST se rechecked the unchanged JAR digest, the 84 XML file count and `build/test-results/test/TEST-com.atstudio.atstudio.config.SalesCandidateTest.xml` with all 42 cases passing. A focused rerun uses `gradlew.bat --offline --no-configuration-cache -PsalesCandidate=true test --tests '*SalesCandidateTest'`.

Separate MA controls passed 21 deployment tests and 10 offline B2 roundtrip tests. The earlier 251 passing B2-focused tests preceded the last added payment case. These runs are separate from the packaged MySQL observation.

## Risks and rollback

The guard checks current trial state at startup. It cannot prove the origin of unmarked accounts, detect a manually reset ledger or control later concurrent imports. Keep trial archives isolated and independently verify the source, ledger, roster, retained records and protected files before any future cutover. This run involved only generated local data and no remote services, actual payment, backup job or production migration. To roll back, stop the preview and withdraw this WI's changes to the three listed paths and the matching pin together. Keep the old preview offline because it accepted the mixed fixture.
