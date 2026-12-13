# Evidence Pack — WI-20261213-ATS-006

2026-12-13 KST · qa-integ · Windows Python 3.14.3 · main 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 with pre-existing changes.

## Summary and DoD

- [x] Prepared independent observation and temporary prerequisite inspection using unchanged WI047/03 artifacts. No activation path.
- [x] Tested missing, conflicting and changed inputs, failed observations, blocked time, protocol rejection and bounded cleanup offline.
- [x] Confirmed a local synthetic backup and restore with the MA-authorized WI023 disposable MySQL/Java loopback fixture and three WI047/03 modules. No existing DB, private inputs, external connection, cloud, payment, live mail, QEMU, Git write or B1 mutation.

## Reference documents

Context from the [handoff](WI-20261213-ATS-006-handoff.md) under .claude/config/context-injection-rules.json for qa-integ, integration testing, tier 0 required.

| Tier | Pointers |
|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md |
| 1 | docs/policies/{security-policy,quality-gates,access-control-policy}.md |
| 2 | docs/index.md, [REQ002](../user/REQ-20261213-ATS-002.md), evidence-pack-standard, eval-report-template, December 12 WI001, 020, 021, 024, 028–049, December 13 WI001–003. No frontend work. |
| 2 | scripts/deployment/backup/{b2_native,b2_rehearsal,successor,daily_native,b2_link,b1_final,b2_evening,b2_evening_pc}, WI036 and WI041–043 builds. [WI031](WI-20261212-ATS-031-evidence-pack.md) describes the prior Windows exercise. [WI049](WI-20261212-ATS-049-evidence-pack.md) was an unarmed guest test. [WI047](WI-20261212-ATS-047-evidence-pack.md) supplies the 03 pins. |

## Evidence pointers

[New sources and runbook](../../scripts/deployment/backup/b2_field/) and [local output](../../build/WI-20261213-ATS-006/). See also the [Korean report](../user/WI-20261213-ATS-006-summary.md).

Updated the WI006 paragraph in [REQ002](../user/REQ-20261213-ATS-002.md). Searching scripts and deploy for `atsb2rehearsal|atstudio-b2-rehearsal` located preflight and test paths only. The existing full_restore_prep/full_ops.py supervises a pinned historical restore. host_adapter.py targets cold preservation. Neither supplies an end-to-end WI047/03 synthetic Linux runner.

| File | SHA-256 |
|---|---|
| media.py | 1d3389aa7ca39cf942c2a016f396ba9389b9785b111e3d0dd8c34e498f386d55 |
| prepare.py | 261d356f3bb8e755f7b241dd9d7394ffe2c87cd91a9e067e24870ce01ba42929 |
| stage.py | 95e0200ba7f7feda6c0674f99b19b2ef7207eefd3edc4d2be2a1a603fdf1a342 |
| test_field.py | 6fc617375052ed2042a09a68687ea2b4b24c71d6077760dbdd6eda0eaaf3f630 |
| observe.stdin, 18,333 bytes | f651d2274bbd11cfb52900df6a65282f3b6377db879b5ce569ce84f98420d619 |
| stage.stdin, 534,639 bytes | 8ed1e463f351d715d2daf4e393f821734b7d5a9b23b913bfe88eef8c2e85f365 |
| tests.log | 01fe3f755ca89b5c4fbe81cccfa96fec8d8175f7df660fe6b9fff6d462f0a931 |
| media01.log | 6d62ab9e96a2ed9574601cf378fda94265a93337830379186623b22a270ba70d |

## Commands and tests

From scripts/deployment/backup/b2_field run each script with `python -I -S -B`. The README includes root-relative commands.

- `prepare.py --build` once followed by `prepare.py --check` reproduced both byte strings. Original WI047/03 probe and ZIP pins are in stage.py. No signer or arm in either payload.
- `test_field.py -v` passed 9/9 with no failures or skips in 0.057 s in the recorded run. An earlier 9/9 took 0.061 s. Child outcomes and POSIX mode representation were simulated on Windows. File conflicts, corruption and inventory were exercised locally.
- `media.py` passed once. It verifies WI023 harness bytes and uses ZIP imports for online_restore.compare_sql, online_capture.Mailbox and backup_protocol.backup_snapshot. The historical fixture pins the B2 JAR, schema, ffmpeg and local restic. The first encrypted snapshot restored 52 tables with eight rows. Frozen and cold Java boots passed media checks. The cold run froze six references, pinned a second capture, restored its bytes and released the mailbox. No second database import. Both fixture databases stopped and the temporary directory was removed. Only allowlisted progress text was retained.

## Risks and rollback

The assigned agent performed no host activity. Observe and stage results depend on the operator, clock, host and system controls. The original quiet window blocks 00:25 to before 04:00 and 21:16 through 23:35:00 KST. No Linux ownership, live mounts, cgroup isolation, actual B1 continuity, service execution, real transfer or operational restore is established by these tests. Withhold both payloads on drift. Preserve claims, unknown outcomes and partial directories for independent reconciliation. No runtime rollback needed for this work. No dependent WI in the handoff.
