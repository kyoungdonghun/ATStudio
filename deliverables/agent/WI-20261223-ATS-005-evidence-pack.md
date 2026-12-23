# Evidence Pack · WI-20261223-ATS-005

## Summary

On 2026-12-23 KST, se added a reconciliation gate to the isolated trial closure and checked the sales projection inside the MySQL transaction and during readback. The B2 application and existing trial evidence were left intact.

## Scope and completion

- [x] Check malformed, uncertain and unresolved financial records before launching the Java erasure test and again before its valid closure call.
- [x] Exercise a valid charge, zero-value registration, finalized refund and expired subscriptions in the local MySQL drill.
- [x] Prove refusal before erasure on 26 isolated fixture mutations and compare the source, destination, launch table, files and ledger with the exact pre-attempt snapshot.
- [x] Verify the 12 copy tables against a separate list, keep 48 tables empty, require a fresh trial control and check the exact reviewed recordings.
- [x] Demonstrate transaction rollback on contamination and withheld receipt after committed drift.

## Reference documents

The [handoff](WI-20261223-ATS-005-handoff.md) provides the following context for se, local rehearsal implementation. The rule source is `.claude/config/context-injection-rules.json`, required tier 0 for se, project tag ATS from `.claude/config/workspace.json`.

| Tier | Handoff pointers | Application |
|---|---|---|
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` | Scope, engineering and evidence conventions |
| 1 | `docs/policies/{security-policy,quality-gates}.md`, `docs/architecture/system-design.md` | Isolation, authority and quality checks |
| 2 | `docs/index.md#current-decision-entry`, [current REQ](../user/REQ-20261223-ATS-001.md), [REQ-031](../user/REQ-20261220-ATS-031.md), [WI121](../user/WI-20261220-ATS-121-summary.md) | Roadmap item ⑰ and remaining restrictions |
| 2 | [WI002](WI-20261223-ATS-002-evidence-pack.md), `scripts/sales_migration/` | Pre-closure gap and required negative checks |
| 2 | `.agents/skills/react-best-practices/AGENTS.md`, `docs/standards/frontend-standards.md` | Conditional UI references, no frontend changes here |

## Evidence pointers

Paths below are relative to `scripts/sales_migration/`.

- [WI109](WI-20261220-ATS-109-evidence-pack.md) covered a source already marked closed. [WI119](../user/WI-20261220-ATS-119-summary.md) exercised closure without a payment. WI002 documents the nullable payment links in `src/main/java/com/atstudio/atstudio/service/B2TrialRecords.java` and the ordering in `B2TrialErasureService.java`. The service writes its close record before processing the members. No malformed record was deliberately erased to demonstrate the gap.
- `project.py:164–236` shares the order-to-payment and payment-to-order checks across both phases. A charged DONE order requires a positive amount, confirmation, a nonblank provider reference without whitespace and its own entitlement and agreement. Settlement states, outstanding key work, terminal statuses, matching owner, provider, price plan, amount, billing cycle and byte-for-byte provider reference are checked. A zero-value registration may have no payment. The historical plan is compared across order and payment, since the current entitlement can change.
- `check_closure.py:13–80` checks the two-member fixture roster, initial independent ledger and database control, allowed source tables, reviewed files, fresh target and absent claims before creating the fixture login. Even matched settlements stay outside this generated cohort. Attachments, inquiries and external registrations require a separate disposition decision. `ClosureProjectionTest.java` checks the existing ledger header and runs the same source query through JDBC after the stale-plan refusal and immediately before the valid close.
- `check_closure.py:81–213` creates a trial charge and zero-value registration plus an administrator refund and two expired entitlements. After closure, only the administrator's rows remain in the four financial source tables. These rows test exclusion independently of Java deletion.
- `project.py:16–35,214–217,257–276,323–339` checks the actual inventory and the disjoint destination sets. It executes the same assertions before COMMIT and on a separate read before issuing the receipt. Recording count and exact values, fresh control, reviewed administrator IDs and cleared refresh tokens are independent of the 48 exclusions.
- `test_preclose.py:9–81` compares MySQL EXTENDED checksums for all 115 source, target and launch tables, both sets of generators, source file SHA-256 values and independent ledger bytes on every refusal. There was no fixture login input, generated JDBC query, verified head, reservation, receipt, destination folder or launch. The cases cover 20 single-field mutations, two foreign-owner links where both order and payment agree on the wrong owner, an occupied target, an inquiry and two settlement states. A positive preflight before and after the payment mutations prevents an unrelated persistent hold from masking the checks.
- `test_preclose.py:83–133` compares the copy contract against a separate list. An inserted synthetic verification token in the actual MySQL transaction triggers error 3819, rolling back users, token and launch. A changed recording code directly after commit keeps the launch and reservation, suppresses the receipt and denies replay. These are deliberate fault injections in separate disposable instances.

## Commands and tests

Windows, local loopback MySQL 8.0 tools from `rehearse.isolated()`, random port and fresh temporary data directory checked against `@@datadir`. The fixture uses generated files and accounts. Java uses the offline Gradle wrapper with an isolated build directory and project cache. The closure test fails on any attempted billing cleanup.

| Command | Result |
|---|---|
| `python -B -m scripts.sales_migration.check_closure` | PASS. Java closure, two generated trial users erased, one retained administrator, six plans, two audio hashes, likes 1/0, next user ID 42, repeated closure and projection denied. The pricing label is the historical fixture identifier `ats-local-18-20261220`. |
| `python -B scripts/sales_migration/test_rehearse.py -v` | PASS 6/6 in 203.641 s. Closed-source financial checks, restricted playback, drift and success, rollback, stale closure and interrupted receipt with listen-only media. |
| `python -B -m unittest -v scripts.sales_migration.test_preclose` | PASS 4/4 in 90.005 s. Independent copy inventory, pre-commit and post-commit fault injections, 26 pre-close refusals. |

PowerShell did not expand a brace expression or wildcard paths for several initial read-only searches. Explicit file paths and directory searches with `rg -g` succeeded. No claim or database operation was retried as part of correcting those searches.

A local `python -B -` check matched the four tested SHA-256 values, parsed the three Python sources with `ast.parse`, resolved the WI links and checked the four helper files and two documents for trailing whitespace and credential markers using the pattern from `scripts/sales_isolation/pack.py`. This bounded check passed. `Get-FileHash` matched the WI002 digest of `B2TrialRecords.java`.

## File identity

SHA-256 of working-tree bytes. Original values also appear in WI002. Historical hashes and packages were left unchanged.

| File | Before | Tested |
|---|---|---|
| project.py | `098072f03065220ada7a955b1f0af415352fab162e3dece354e87394abf8599e` | `c95543e1d09686b2e8d29cfc9ef815221658e35f35771f9e0f24ddf871c284aa` |
| check_closure.py | `df360d7f4556ae7ce795ef6a7a41feee1489e1cc12c7f2b59d640e64908e8089` | `e8656d742cd98d114f2aba174a7401993ff6da995c094bec0cd5324beb97278b` |
| ClosureProjectionTest.java | `d5ec792547e2b7439994bc614576027d0fac8954dfebd1337977f16fb03f6c4c` | `790967a680a2c55409b8ea720e98f45ba49ad101fdb62db008ce4f461d32f20e` |
| test_preclose.py | New | `d1c5bf3eac090aa9f4ccc853f342a921ea18d278f7e3ad631e52f7d0d6d91bba` |

## Risks and rollback

- The source and target are frozen and exclusive to the harness. The drill does not establish concurrent-writer protection, external reconciliation, retention authorization, real erasure, live migration, provider operation or sales readiness. The retirement and reconciliation flags are synthetic assumptions.
- `scripts/validation/sales_pc/pc_operator.py` includes `project.py` in its reviewed fingerprint. Prior PC approval cannot cover changed bytes. `scripts/sales_isolation/pack.py` already expected LF-normalized prefix `287d3177` versus `4df644aa` before this WI and `f29e4eff` after it. Keep those runs on hold pending independent review. No pins, applications, existing databases, schedules or provider settings were modified.
- To withdraw these changes, hold the drill, restore just the three changed helper files from their verified pre-WI versions and withdraw the new test. Preserve previous evidence and any uncertain launch or receipt for investigation. Never clear a real claim or replay an uncertain closure.
