# Evidence Pack · WI-20261220-ATS-111

## Summary

RE, Windows, 2026-12-20 KST. Original 16 has local recovery evidence for a frozen projection on the same MySQL instance and an offline seven-slot monitor replay. Sales opening remains on hold.

## Scope / DoD Check

- [x] Isolated projection, logical dump, disk copy, empty schema restore, identity and damage rejection.
- [x] Restart simulation, missing ticks and evidence replay. Operational deployment remains outside scope.

## Reference Documents

[Handoff](WI-20261220-ATS-111-handoff.md), [REQ](../user/REQ-20261220-ATS-031.md), WI019, WI020, WI103. Injected references follow the packet.

| Tier | Inputs | Purpose |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md | Scope and evidence |
| 1 | docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md | Boundaries |
| 2 | docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md | Decisions and reporting |

## Evidence Pointers

- [Restore drill](../../scripts/validation/sales_control_restore.py) lines 17–60 place a synthetic pending order after projection of the six seed plans using the ats-local-18-20261220 identifier. The test requires user 2, KRW 9,900 and next order ID 7111. Lines 61 onward use a temporary SELECT identity on the isolated server, two logical dumps, two file roots and both launch files. A pre-dump snapshot binds the tables, contents, generators, media, launch row and expected receipt. Import uses two new schemas. Only the recovered copy receives the wrong UUID in the last negative test.
- [Restart tests](../../scripts/validation/synthetic-full-restore/test_sales_watch_restart.py) use immutable tick and byte pairs and new Watch objects at each boundary. The caller supplies historical observations and calls finish even if the last tick is absent.
- New scripts SHA-256 prefixes 0c8199be50da1803 and 1edb7d4044ccc7fa respectively. Workspace main 207627434fa350a8908f9d4eb02d1115a9ce9496 with unrelated edits.

## Commands & Outputs

From repository root on Windows with the existing MySQL 8 and FFmpeg fixture dependencies.

~~~powershell
python -B -u scripts/validation/sales_control_restore.py
python -B -m unittest discover -s scripts/validation/synthetic-full-restore -p "test_sales_watch*.py"
~~~

## Tests

First import failed the aggregate comparison. A diagnostic comparison isolated the mismatch to the 62-table DDL hash. Names, row hashes, generators and control matched. MySQL rendered an extra explicit CHARACTER SET utf8mb4 before utf8mb4 collations after reimport. The local comparator removes this redundant rendering and independently compares effective column charset and collation. No shared migration or backup helper changed in this WI.

Corrected run exited 0, PASS and CLEAN. After parallel migration edits, a confirmation run with project.py SHA-256 098072f03065220ada7a955b1f0af415352fab162e3dece354e87394abf8599e checked before and after execution also returned PASS and CLEAN. All 62 sales tables plus launch, four files and both markers matched. Appending one byte individually to each of eight copied inputs failed before import. A mutated launch UUID failed verification. Watch suite passed 33 tests including five new methods covering all restart boundaries, missing reports, missing final tick, duplicate and reordered ticks, malformed input, damaged receipt and replays.

## Risks / Rollback

No real backup, cross-instance rebind, credential recovery, application restart, JAR verification, financial transaction, provider reconciliation, actual independent service, durable journal, delivery, scheduler, live data or remote access. The order is a storage marker. Only synthetic writers were used and all were stopped during capture. Two separate dumps do not establish atomicity under concurrent writes. The in-memory pin detects accidental corruption, without authenticating an external source. Temporary resources are scoped to rehearse.isolated. Withdraw only these two scripts and corresponding reports to roll back.

## Follow-ups

WI112 should retain the hold pending separate proof of safe recovery authority across instances, coordinated capture, application restart with the matching release, reconciliation of pending payments and independent monitoring including terminal silence.
