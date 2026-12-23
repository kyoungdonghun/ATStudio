# Evidence Pack WI-20261223-ATS-004

## Summary

RE restored synthetic sales and launch state into a fresh local MySQL server using the original schema names. Data matched and Python admission denied the new server. [Handoff](WI-20261223-ATS-004-handoff.md) · [Summary](../user/WI-20261223-ATS-004-summary.md)

## Scope and DoD

- [x] Use two concurrent disposable instances with distinct data directories, loopback ports and UUIDs.
- [x] Compare table definitions, rows, ID generators, the launch record, media and private files. Recheck source state.
- [x] Reject damaged artifacts, missing or mismatched proof, release drift and foreign server identity. Preserve the original control record.
- [x] Retain the six existing roundtrip controls and add five focused regression tests.

## Reference documents

Injected per `.claude/config/context-injection-rules.json`, reliability testing, role `re`, required tiers [0]. Project tag ATS from `.claude/config/workspace.json`.

| Tier | Handoff references | Purpose |
| --- | --- | --- |
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` | Scope, testing and reporting |
| 1 | `docs/policies/{security-policy,quality-gates}.md`, `docs/architecture/system-design.md` | Isolation and evidence |
| 2 | `docs/index.md#current-decision-entry`, [REQ001](../user/REQ-20261223-ATS-001.md), [REQ031](../user/REQ-20261220-ATS-031.md), [WI121](../user/WI-20261220-ATS-121-summary.md), [WI003](WI-20261223-ATS-003-evidence-pack.md) | Local step ⑯ boundary and prior results |
| 2 | [Fixture](../../scripts/sales_migration/rehearse.py#L32), [drill](../../scripts/validation/sales_control_restore.py) | Server lifecycle and recovery |
| 2 conditional | `.agents/skills/react-best-practices/AGENTS.md`, `docs/standards/frontend-standards.md` | No React change |

## Evidence pointers

- Changed [sales_control_restore.py](../../scripts/validation/sales_control_restore.py#L45). The snapshot requires the original server ID, release, digest and two independently checked files. It compares the table inventory, normalized DDL, effective charset and collation, every row via ordered hashes, auto-increment values and all four referenced files. The pending fixture order and next ID 7111 are explicit assertions.
- [Proof checks](../../scripts/validation/sales_control_restore.py#L103) use a valid source server to isolate missing files, single-file substitutions, a wrong supplied digest and a different release. [Recovery](../../scripts/validation/sales_control_restore.py#L119) verifies the pinned copy before import. The original control row remains unchanged on the destination. A distinct server UUID alone is sufficient for [verify_launch](../../scripts/sales_migration/project.py#L135) to deny admission. The script checks the restored state again after denial.
- [Run](../../scripts/validation/sales_control_restore.py#L133) damages each of eight disposable copies separately and repairs it from the pinned capture. The final comparison covers sales and control state, the capture, launch admission, closed source rows, generators and files. The source has a temporary read-only dump user for this drill. System accounts and server metadata are outside the business data comparison.
- Added [test_sales_control_restore.py](../../scripts/validation/test_sales_control_restore.py). Offline tests cover identity reuse, missing identity, dump drift, a rebound control row, proof probes, pre/post-admission drift and accidental admission.

## Commands and tests

Windows, Python 3.14.3, locally installed MySQL 8.0.45 and the fixture's FFmpeg. Run in PowerShell from the repository root. The drill ran on December 23, 2026 from 15:18:52 to 15:19:22 KST.

~~~powershell
python -B -u scripts/validation/sales_control_restore.py
python -B -m unittest discover -s scripts/validation -p 'test_sales_control_restore.py' -v
python -B -m unittest discover -s scripts/validation -p 'test_sales_roundtrip.py'
~~~

The drill printed PASS for `ats-local-18-20261220`, 62+1 tables, four files, eight damaged copies, proof, release and UUID rejection, and unchanged source data. CLEAN followed both context exits. Unit tests passed 5/5 and 6/6. After the concurrent migration update, a fresh drill from 15:20:44 to 15:21:18 KST returned the same PASS and CLEAN, and both unit suites passed again. No failed trial or test attempts. The release string identifies the Python fixture only.

| File | SHA-256 during testing |
| --- | --- |
| `scripts/validation/sales_control_restore.py` | `7fb236f961bea03ace82afdae071ec310d848cdd9d531d98c01990f948ceae22` |
| `scripts/validation/test_sales_control_restore.py` | `7294b19a66c480c587da23fa5faa21f79086ea81a465a962abdbc06f11015b4e` |
| `scripts/sales_migration/rehearse.py` | `98f307cb23d74d267a680abc52e2e1c317b3d9b24ef528f9e07247cbd85cb44b` |
| `scripts/sales_migration/project.py` first run | `098072f03065220ada7a955b1f0af415352fab162e3dece354e87394abf8599e` |
| `scripts/sales_migration/project.py` second run | `c95543e1d09686b2e8d29cfc9ef815221658e35f35771f9e0f24ddf871c284aa` |

## Risks and rollback

Two quiescent dumps and a local file copy assume no concurrent writers. No external backup, independent key recovery, JAR startup, scheduling, port 18083, provider operation or real data was involved. Admission on a replacement server remains blocked. A resumption procedure needs a separate decision and verification. Repeat the drill after migration logic changes.

To withdraw this change, revert only the WI004 edits to the drill (prior SHA-256 `afc30c6ac760c6448f1c44c7f87a8027c82c0426f3915775ee16baa2bd2e51a3`) and remove its new unit test. Preserve prior evidence and unrelated work. No service or data rollback is needed.
