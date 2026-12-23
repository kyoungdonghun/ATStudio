# Evidence Pack WI-20261220-ATS-119

## Summary and scope

Independent CR, 2026-12-20 KST, Windows local main 207627434fa350a8908f9d4eb02d1115a9ce9496 plus existing worktree changes. [REQ-031](../user/REQ-20261220-ATS-031.md) original 16 and 17. Two separate synthetic runs passed. Original 18 remains on hold.

- [x] Check Java closure, ownership, retained data, pricing projection and duplicate refusal.
- [x] Check the launch control restore, capture boundaries and synthetic monitor restart.
- [x] Record prior limitations and operational gaps. No changes to application code or shared projection logic.

## Reference documents

[Handoff](WI-20261220-ATS-119-handoff.md) from MA per .claude/config/context-injection-rules.json, CR review. Direct evidence [WI-111](WI-20261220-ATS-111-evidence-pack.md), [WI-113](WI-20261220-ATS-113-evidence-pack.md), [WI-118](WI-20261220-ATS-118-evidence-pack.md) and [WI-103](WI-20261220-ATS-103-evidence-pack.md).

| Tier | Packet pointers | Purpose |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md | Scope and evidence |
| 1 | docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md | Access and verification |
| 2 | docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md | Decision and reporting references |

## Evidence pointers and findings

1. WI-118 inherited the historical 11c release from [project.py](../../scripts/sales_migration/project.py#L13). Its admin comparison started after closure. The new [harness](../../scripts/sales_migration/check_closure.py#L142) selects the pricing ID from the current [SalesJourney contract](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesJourney.java#L48) by a process-local override. The Java test runs the real package-private service in an isolated offline Gradle test. It does not launch the sales JAR.
2. [ClosureProjectionTest.java](../../scripts/sales_migration/ClosureProjectionTest.java#L49) verifies the exact two SIGNUP owners and verification states. The plan digest includes ordered owner IDs and enrollment keys. The same count with a wrong digest is refused before writing the ledger. The valid closure erases both, completes with no held owner or pending file, appends one CLOSE and matches the database head. Duplicate closure and startup of the closed trial are refused. Billing work fails the test. See [closeTrial](../../src/main/java/com/atstudio/atstudio/service/B2TrialErasureService.java#L99), [ownership](../../src/main/java/com/atstudio/atstudio/service/B2TrialRecords.java#L18) and [gate](../../src/main/java/com/atstudio/atstudio/service/B2TrialWorkGate.java#L71).
3. [check_closure.py](../../scripts/sales_migration/check_closure.py#L74) binds administrator attributes including the generated password hash via an in-memory aggregate, six plans, album links, track and album rows, generators and both media files before closure. Source refresh marker remains, destination refresh token is NULL. The revised fixture mixes trial and admin likes. The closed archive retains aggregate plays/downloads 77/88 and track/album likes 2/1 even after the trial pairs are removed. Projection resets the first pair to 0/0 and recomputes likes to 1/0. Both rosters contain only admin 1. Next user ID 42 is checked by metadata. The destination recording matches generation 2, original hash and synthetic ISRC. After adding three destination plays, a duplicate projection fails with already claimed. Destination rows, closed source rows, source media, generators, ledger and launch evidence remain consistent.
4. [sales_control_restore.py](../../scripts/validation/sales_control_restore.py#L98) uses its own preclosed fixture. A synthetic pending order for 9,900 KRW and next order ID 7111 survive import. Compare DDL with the existing collation normalization, row digests, generators, four media files, the launch row and two markers. Require exactly eight inputs, check damage to each, and separately reject each missing marker, another release and an incorrect stored UUID. Only the restored test control receives the UUID mutation. The original capture and source snapshot are checked again.
5. [test_sales_watch_restart.py](../../scripts/validation/synthetic-full-restore/test_sales_watch_restart.py#L39) covers lost prefixes and final silence of one through seven slots. Every incomplete week holds. The caller replays supplied history and invokes finish. A real service restart, persistence or alert delivery was not exercised.

## Commands and tests

From the repository root with local MySQL 8, FFmpeg, JDK and cached Gradle dependencies. Each SQL drill starts a disposable server on an ephemeral loopback port and verifies its data directory via [isolated](../../scripts/sales_migration/rehearse.py#L32).

| Command | Result |
|---|---|
| `python -B -u -m scripts.sales_migration.check_closure` | First modified run passed Java then failed the retained source comparison before transfer. Corrected run exited 0 with Java closure and pricing projection PASS. |
| `python -B -u scripts/validation/sales_control_restore.py` | Exit 0, PASS and CLEAN, 62 sales tables plus launch, 4 files, 8 damage refusals and all launch negatives. |
| `python -B -m unittest discover -s scripts/validation/synthetic-full-restore -p "test_sales_watch*.py"` | 34 passed in 0.045 s. |

Minimal reproduction of the first mismatch used a fresh seed_open_source in isolated(), with no Java closure. Compare preserved_source before and after p.contents over all source tables. Admin, prices and catalog matched. Only generators changed. MySQL began reporting next ID 1 for previously unopened empty tables. Lines 84–91 now read each table before both generator comparisons. No generator values are ignored.

### SHA-256 of working files

| File | Raw digest after verification |
|---|---|
| check_closure.py | df360d7f4556ae7ce795ef6a7a41feee1489e1cc12c7f2b59d640e64908e8089 |
| ClosureProjectionTest.java | d5ec792547e2b7439994bc614576027d0fac8954dfebd1337977f16fb03f6c4c |
| sales_control_restore.py | afc30c6ac760c6448f1c44c7f87a8027c82c0426f3915775ee16baa2bd2e51a3 |
| test_sales_watch_restart.py | b2bc1e25140064ff3afb8e2895380a83d2bc10f4759530cdf1254e7f2418eef5 |
| project.py unchanged | 098072f03065220ada7a955b1f0af415352fab162e3dece354e87394abf8599e |

## Risks, rollback and follow-up

The two drills do not form a single end-to-end backup. A temporary local ledger is separate from the media roots but lacks independent custody. Closure covers SIGNUP only. External retirement, ownership approval and reconciliation flags are assumptions. No real user data, private configuration, provider operation, remote backup or Git write was used.

Two sequential dumps assume quiescent writers. Media and receipt pins live in memory. The control restore uses replacement schema names on the same server UUID. [RestrictedSales.current](../../src/salesRelease/java/com/atstudio/atstudio/config/RestrictedSales.java#L303) requires exact database names and fixture users. Neither the one-admin projection nor the storage-only order fixture proves application startup. Secret recovery, billing key continuity, offsite or cross-instance recovery, independent release authorization, reconciliation, concurrent capture and durable monitoring remain open. Never edit identity or launch evidence to enable a restart.

Withdraw only the WI-119 hunks in these four test files and the two WI-119 reports if needed. Preserve WI-111 and WI-118 originals, historical evidence and all other work. The handoff lists no downstream WI. Keep operational cutover on hold.
