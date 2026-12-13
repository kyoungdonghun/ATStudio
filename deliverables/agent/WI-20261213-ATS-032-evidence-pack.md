# Evidence Pack · WI-20261213-ATS-032

## Summary and scope

2026-12-13 KST, cr, local Windows review of WI026–031. MA also requested an independent 50-case rerun and a limited WI033 byte comparison. No new review blocker in the corrected playlist code or generated archives. Authentication feedback failures and operational dependencies remain open.

- [x] Checked pre-fix failure, correction, eligibility boundaries, retained playlists, unchanged payment logic and scoped fixture edits.
- [x] Rechecked both release inventories, browser receipts, staged tests and archive member differences. Preserved all failed attempts.
- [x] Updated [REQ004](../user/REQ-20261213-ATS-004.md) and [summary](../user/WI-20261213-ATS-032-summary.md). These, this pack and local output under `build/WI-20261213-ATS-032/` are the only review edits.

## References

Injected review context per [handoff](WI-20261213-ATS-032-handoff.md) and `.claude/config/context-injection-rules.json`.

| Tier | Inputs |
|---|---|
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` for bounded work, tests and traceability |
| 1 | `docs/policies/{security-policy,quality-gates}.md` for isolated verification and redaction |
| 2 | `docs/index.md`, [SR-72](../../docs/SR/SR-72.md), [WI024](WI-20261213-ATS-024-evidence-pack.md), REQ004, WI026–033 and the deployment history in the handoff. [WI019](WI-20261213-ATS-019-evidence-pack.md) and [WI047/03](WI-20261212-ATS-047-evidence-pack.md) supply original pins. |

## Code and test evidence

`git branch --show-current`, `git rev-parse HEAD`, scoped `git status --short` and `git diff` showed main at `0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81` with prior and concurrent edits. Reviewed the supplied hunks and new JPA test, not a clean checkout.

- [WI026](WI-20261213-ATS-026-evidence-pack.md) reproduced 3→4 and 10→11. Its eight passing characterization tests assert the old defect. [WI028](WI-20261213-ATS-028-evidence-pack.md) repeated the eight synthetic cases with corrected expectations. The seed now runs only when the owner has zero active playlists (`PlaylistService.java:287–299`). This interpretation of SR-72 preserves renamed and existing lists and prevents an empty library. No title lookup, deletion or new lock. The ordinary manual creation limit at lines 55–57 and existing finalization order in `PaymentCommandTransactionService.java:554–617` remain unchanged. The tests cover same-order replay, conflict, failure, empty and full libraries. Trial eligibility and provider calls are mocked in this slice. No proof of concurrent MySQL behavior or historical data repair.
- `PlaylistDefaultIntegrationTest.java` covers inactive rows, another owner and 1, 3 or 10 retained active lists. `PaymentReturningSubscriberIntegrationTest.java:186–198` wraps only the conflicting-order setup in a transaction. The ambiguity assertion remains. WI028 preserved a 49/50 run with a pre-existing lazy initialization failure, then 12/12 and 50/50 after repair.
- **Independent JUnit 5 rerun** from root, one-time `python -I -B -S build/WI-20261213-ATS-032/reg.py`. The [helper](../../build/WI-20261213-ATS-032/reg.py) uses WI028's environment allowlist, a new exclusive reg.log and [isolated init script](../../build/WI-20261213-ATS-032/reg.gradle). Gradle offline, two workers, ordinary mode. For a fresh run use a new scratch directory under build and adjust both output references in the init script. Keep old logs private. Both exit and [XML](../../build/WI-20261213-ATS-032/reg/test-results/test/) confirmed success in 44 s.

| Suite | Passed | Failed, errors or skipped |
|---|---:|---:|
| PlaylistDefaultIntegrationTest | 4 | 0 |
| PlaylistServiceTest | 29 | 0 |
| PaymentReturningSubscriberIntegrationTest | 12 | 0 |
| PaymentProviderSuccessRecoveryIntegrationTest | 2 | 0 |
| TestUserBootstrapRunnerTest | 3 | 0 |
| Total | 50 | 0 |

## Candidate and frontend evidence

- `python -I -B -S build/WI-20261213-ATS-029/check.py check bb81652fbfc09fecc6a142a6bc54742f1b8786a5f8506254b22c24e209eb42f2` passed. WI029 manifest `6c576385fe333a59d43a96a49856732e620c1b41d1fa0f596c06b0393fb661f1`. Independent Python SHA-256 reconstruction of both sorted 153-file manifests and JAR central directories found 152 identical frontend files and exactly one changed JAR file, PlaylistService.class, among 960 regular files in 1,035 entries. No additions or removals.
- Compared all compiled main classes under WI026 and WI028 `a/g`, WI029 `b2-20261213013729/gradle` and `b2-20261213013931/gradle` to the matching JAR entries. All 751 matched in each case, WI026 against the original December 12 WI020 and the others against WI029. An initial comparison also assumed the ordinary WI032 run had the exact B2 class set. That check failed. Inspection found precisely the five extra FixedTrack221 maintenance classes expected under `build.gradle:159–175`. All 751 shared classes matched and neither B2 JAR contains the extra classes.
- [WI029](WI-20261213-ATS-029-evidence-pack.md) covered four fresh-account lifecycle combinations on Spring/H2, synthetic provider and mail, including library persistence and post-withdrawal erasure. [WI030](WI-20261213-ATS-030-evidence-pack.md) used the exact new JAR in a separate scratch copy after original WI007 verification, with eight other fixture files unchanged and the existing socket guard. The owner verified 52 tables and eight rows, media and denials. Independently compared desktop/mobile receipts and eight PNGs in WI022/012710 and WI030/014307. All eight pairs matched. Both new viewports recorded 206, successful seek/resume, and 404, 404, 401 denials. The WI022 browser script serves WI020's byte-identical frontend.
- [WI027](WI-20261213-ATS-027-evidence-pack.md) staged seven test or setup changes. Read-only reconstruction of source.sha256 and staged.sha256 matched all 368 source files and seven deltas. verified.json reports 89 passed, two failed, no skips or todos. Both client failures concern missing feedback after token storage errors. The session clears before `client.ts:142–151` can signal the old generation. Home remains silent while the protected profile invokes the guard. WI023 remains 66 failures in 1,782 forced B2 cases. These overlapping tests cannot be combined.

## Offline package checks and limits

- Independently rebuilt the [WI031](WI-20261213-ATS-031-evidence-pack.md) ZIP in memory from the pinned WI019 outer ZIP with Python zipfile. Preserved each ZipInfo and member order. Compared all 14 source files against WI019, replaced only app.jar in the nine-member synthetic ZIP, then derived size and hash substitutions in seal.py, db_smoke.py, envelope.py and phases.py. All other members, including the opaque prior worker, were unchanged. The entire regenerated archive matches 71,648,974 bytes, SHA-256 `c60d7ecd68b6af7cf15be2212bc562974033c1a218c73ec462ffc20e5c432332`. `python -I -B -S scripts/validation/verify_b2_wi031.py --check` reproduced 14 members, nine fixture files, four unit renders and 30 rejected controls.
- Limited [WI033](WI-20261213-ATS-033-handoff.md) comparison against the three independent WI047/03 pins. Both 22-module custody inventories matched. Only b2_observe.py's JAR_SHA and its derived custody entry changed. Repacking with original ZipInfo matched the full worker `cc63d83eb7a86b4d42e869f83500802a2d0ee67a743e9dad97c3c24672216032`. The signer was identical. Only ARCHIVE_SHA256 changed in the probe. WI033 owns further tests and reporting.

## Risks and rollback

Existing `scripts/deployment/backup/` paths including `b2_field/stage.py:15–16`, `b2_evening_integration/stages.py:34–36`, `b1_transition/preflight.py:32` and `successor/plan.py:26–27` still reference earlier pins. Withhold automatic integration. The offline archive and comparison grant no activation, VPS, real payment, mail, recovery or acceptance authority. Retain original and corrected evidence separately, withhold mismatched packages and use the WI028 scoped source rollback only if authorized. No operational rollback applies. No blocked WI in the handoff.
