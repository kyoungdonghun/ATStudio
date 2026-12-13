# Evidence Pack · WI-20261212-ATS-027

2026-12-12 KST · se · local Windows Python 3.14.3 · main 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 plus shared working changes

## Summary and scope

- [x] Added the B2 worker's immutable, policy-scoped daily HMAC publisher and verified history reader. A confirmed HOLD can publish a negative result before online state exists.
- [x] Ran positive, failure, replay and cleanup tests with synthetic temporary ledgers and an in-memory key. No deployment, provider, data, scheduling, enrollment or Git index changes.

## Reference documents

[Handoff](WI-20261212-ATS-027-handoff.md) · [Approved REQ](../user/REQ-20261212-ATS-005.md) · [Korean summary](../user/WI-20261212-ATS-027-summary.md). Injected pointers under .claude/config/context-injection-rules.json for se, backup implementation and local tests.

| Tier | Inputs and purpose |
|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md for governance, development, evidence and terms |
| 1 | docs/policies/{security-policy,quality-gates}.md for key custody and validation |
| 2 | docs/index.md, WI-20261204-ATS-001 and WI-20261212-ATS-001/011/012/014/016/020–024 for the pilot, B2 profile, history and release evidence. [WI021](WI-20261212-ATS-021-evidence-pack.md) and [WI024](WI-20261212-ATS-024-evidence-pack.md) identify early HOLD and repository-binding issues. scripts/deployment/{backup,b2_nginx.py} supplies the native and monitor protocols. scripts/validation/synthetic-full-restore and src/main/resources/schema.sql are background scope only. |

## Evidence pointers

| File | SHA-256 of checkout bytes |
|---|---|
| [b2_receipt.py](../../scripts/deployment/backup/b2_native/b2_receipt.py) | a690ae8025d60bb370405b6801a460e13418977cdbf7cf622e8c8e2d4ed0ee41 |
| [test_b2_receipt.py](../../scripts/deployment/backup/b2_native/test_b2_receipt.py) | 466e05f6ec616df5a35747bc67c5e6f569193f746c77e5c4902d700a4519cd3d |

- Lines 22–68 retain root ownership, private key, trusted parent, single-link regular file, setgid spool and no-replace link checks. The private daily witness is the canonical online state for success or an empty object for a confirmed failure. State stays in the private state directory under b2-YYYY-MM-DD.json. Only the minimal HMAC-SHA256 payload is served. The shared spool parent follows the existing nginx candidate with a distinct dated subdirectory and a separate B2 vault.
- Lines 69–123 check scheduler identity, run, approval, stored configuration, pins, attachment custody, predecessor and results. A current confirmed HOLD requires both claims, a retained scheduler lock, no results, explicit separate reconciliation and no restore. Success requires the verified release from the expected repository, release before 03:29 KST and export by 03:30. A recomputed inner receipt and outer state digest cannot substitute a different repository.
- Lines 124–203 verify every signed predecessor against its private state and both ledgers, reject sequence gaps, reuse, state drift and partial publication, and return only predecessor snapshot IDs for the WI026 inventory check. The stable policy subject strips daily proofs only. A repeat export of an identical result verifies the existing bytes without replacing them. Dispatch preflight refuses a consumed day.

## Commands and tests

From repository root, the test skill's focused reporting is applied to the Python unittest framework already used for deployment tooling.

~~~powershell
python -I -B -m unittest discover -s scripts/deployment/backup/b2_native -p test_b2_receipt.py -v
~~~

[Initial run](../../build/WI-20261212-ATS-027/initial.log) passed 12/12. The MA identified that a separate spool parent would diverge from the WI021 nginx aliases. After aligning the parent and moving the final clock check directly before the public hard link, the [expanded run](../../build/WI-20261212-ATS-027/alias.log) passed **13/13** in 5.585 seconds with no skips. Counts overlap.

The generated eight aliases and exact probe bytes match. Tests cover a year boundary, 14 retained plus seven new synthetic IDs, changing daily proofs, duplicate, early HOLD, uncertain HOLD, mismatch of repository or approval, reused ID, stale or missing receipt, late or interrupted publication, changed ledger or state, invalid MAC, valid MAC with wrong sequence or date, missed day and wrong probe. Every case denies socket creation and subprocess launch, uses a disposable fixture and asserts temporary directory removal.

## Risks and rollback

- The Linux owner, permission, service, source, clock and confinement checks are simulated here. Wire compatibility uses the historical verifier in process. No native installation, authenticated transport, PC task, actual capture or restore, provider, or independent review was performed. WI025 owns integrated packaging and tests. The new private day witnesses require protected storage with the same custody as online state. Signed public bytes omit repository identity, so the server must continue to check it.
- A crash between links, unknown claim, late result or missing witness requires reconciliation. Preserve all claims, evidence, private states and published results. Never reset the ledger or retry capture automatically. Commissioning requires separate authority, a new private 32-byte HMAC key, separate policy spool, probe and access controls. Rollback of this local preparation means setting aside the new module and test with the unarmed capsule. Existing pilot files and evidence remain untouched.
