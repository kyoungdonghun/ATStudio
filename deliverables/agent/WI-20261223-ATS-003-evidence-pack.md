# Evidence Pack WI-20261223-ATS-003

## Summary

RE compared the B2 schedule definitions with sale recovery evidence and ran 44 offline checks plus a pinned local artifact comparison. [Summary](../user/WI-20261223-ATS-003-summary.md) · [Handoff](WI-20261223-ATS-003-handoff.md) · [Approval](../user/REQ-20261223-ATS-001.md)

## Scope and DoD

- [x] Identify the schedule windows, distinct release profiles and launch constraints.
- [x] Trace isolated restore, synthetic monitoring, performance and restart results to their owners and environments.
- [x] Give reproducible offline checks and distinguish test results from proposed drills.

Windows, 2026-12-23 around 15:15 KST. Branch `main`, HEAD `93a907c9adf8717fa0069bf7ed4865b1f6ad8fbf`. The worktree contained extensive pre-existing modifications and untracked files. Only this evidence file and its linked summary belong to this review. No staging, rebuild, operator input, private state, service, task, external traffic or live data access.

## Reference documents

Injected pointers per `.claude/config/context-injection-rules.json`, role `re`, required tiers [0], reliability review. The ATS tag comes from `.claude/config/workspace.json`.

| Tier | Handoff pointers | Use |
| --- | --- | --- |
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` | Scope, evidence and terms |
| 1 | `docs/policies/{security-policy,quality-gates}.md`, `docs/architecture/system-design.md` | Isolation and verification boundaries |
| 2 | `docs/index.md#current-decision-entry`, [REQ-001](../user/REQ-20261223-ATS-001.md), [REQ-031](../user/REQ-20261220-ATS-031.md), [WI121](../user/WI-20261220-ATS-121-summary.md), [WI049](../user/WI-20261220-ATS-049-summary.md), [WI119](../user/WI-20261220-ATS-119-summary.md), `scripts/validation/`, `deploy/` | Historical state and test contracts |
| 2 conditional | `.agents/skills/react-best-practices/AGENTS.md`, `docs/standards/frontend-standards.md` | No React change |

## Evidence pointers

### Schedule and monitoring

- [Worker](../../scripts/deployment/b2_evening_live/server_worker.py#L34) lines 34–35 and 560 restrict capture entry to seven KST dates starting December 13 at 23:00. [Server](../../scripts/deployment/b2_evening_live/server.py#L93) emits one calendar rule per date with persistence disabled. [PC plan](../../scripts/deployment/b2_evening_live/pc_install.ps1#L19) has two signing opportunities per day at 22:53 and 22:58, an hourly check starting December 13 at 23:35 for 18 days and an interactive logon trigger. End boundary December 31 at 23:50. [PC monitor](../../scripts/deployment/b2_evening_live/pc_monitor.py#L450) restricts offers to the original dates.
- [December 20 VPS observation](WI-20261220-ATS-046-evidence-pack.md) and [release review](../user/WI-20261220-ATS-049-summary.md) report no next server time, PC success on December 13–15 and 19, and a pre-transfer stop on December 16–18. No current inventory or host status inferred. No sales backup timer was identified in the reviewed release entry points. [SalesRelease](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesRelease.java#L16) defaults to TEST HOLD. The journey and PC modes are distinct. [SalesTestConfirmation](../../src/salesRelease/java/com/atstudio/atstudio/service/SalesTestConfirmation.java#L268) checks for absence of the scheduled annotation processor.
- [Sales watch](../../scripts/validation/synthetic-full-restore/sales_watch.py#L13) uses January 1–7, 2000 KST. It correlates worker, inventory, release and observer views with a 23:40 review tick. [Restart tests](../../scripts/validation/synthetic-full-restore/test_sales_watch_restart.py#L10) replay in-memory history. The observer record is synthetic. [PC mail](WI-20261222-ATS-012-evidence-pack.md), [VPS producer](WI-20261222-ATS-017-evidence-pack.md) and [budget review](WI-20261222-ATS-018-evidence-pack.md) tested independent components offline. Preserve their consumed claims, including an unknown outcome after handoff. Test a durable local sales alert receiver with an omitted final tick, damaged report, lost acknowledgement and restart. Keep external dispatch disabled.

### Restore and workload

- [WI019](WI-20261220-ATS-019-evidence-pack.md) and [sales_roundtrip](../../scripts/validation/sales_roundtrip.py#L117) used a local restic repository, an ephemeral key, a second MySQL instance and the earlier candidate. The 62 tables, 28 rows and six files exclude the later launch pair. The local restic binary matched [the recorded SHA-256](../../scripts/validation/synthetic-full-restore/windows_roundtrip.py#L26) via `Get-FileHash build/WI-20261204-ATS-002-tools/restic_0.19.1_windows_amd64.exe`.
- [WI135](WI-20261220-ATS-135-evidence-pack.md) and [control restore](../../scripts/validation/sales_control_restore.py#L98) used one disposable instance, two renamed recovery schemas, two dumps, reserved and receipt files, and four media or private files. They checked eight damaged inputs, missing launch markers, wrong release and a changed control UUID. The source was quiescent. This drill has no JAR launch or off-host key recovery.
- For a second [isolated instance](../../scripts/sales_migration/rehearse.py#L32), compare definitions, all rows, generators, original launch record and file hashes before testing admission. [Python](../../scripts/sales_migration/project.py#L118), [journey](../../src/salesRelease/java/com/atstudio/atstudio/config/RestrictedSales.java#L317) and [PC](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesPcAccess.java#L85) bind the launch to the MySQL server identity. A foreign UUID must remain blocked. Preserve the original control row. The Java paths also require the exact sales schema name.
- [Restart](../../scripts/validation/sales_read_restart.py#L145) checks the WI135 JAR, owned loopback port 18083, two launches, a 120-second workload deadline, at most 120 requests and an 8 MiB response budget. Each boot performs one login and three concurrent readers with eight calls each. WI135 measured read p95 of 87.99 and 116.09 ms on December 20. These samples do not establish capacity. [B2 load · public summary](../../docs/registry/git-checkpoint-20261223.md#december-19-b2-request-tests) and [recovery](../user/WI-20261219-ATS-016-summary.md) concern the B2 environment.
- Add bounded plan and administrator reads from [pricing routes](../../src/salesRelease/resources/pricing-routes.txt#L31), separate role tokens, resource samples and per-route latency. Stop on identity drift, unexpected status, payload mismatch, exceeded limits or lost listener ownership. Exclude provider reconciliation. Test mock writes separately, preserving order, entitlement, notice and usage counts across restart.

## Commands and tests

Run each from the repository root in PowerShell. The four historical pins below matched [WI135](WI-20261220-ATS-135-evidence-pack.md). The checker compares a saved compiler tree and served bytes. A newer source build requires a fresh independent comparison.

~~~powershell
python -B -m unittest discover -s scripts/validation/synthetic-full-restore -p 'test_sales_watch*.py'
python -B -m unittest discover -s scripts/validation -p 'test_sales_read_restart.py'
python -B -m unittest discover -s scripts/validation -p 'test_sales_roundtrip.py'
python -B scripts/validation/synthetic-full-restore/sales_watch.py
$env:ATS_STOREFRONT_PRICING='18'
python -B scripts/validation/sales_pair_check.py --jar-sha256 6b8968b1b30ceab3e9501d18f397dbced2ff259a6967a0377d5b761310a36c0a --web-sha256 1e336bf37d0109a696cbf816e0d4ed5fdf9e3711da24a838c797bc60130b016f --sql-sha256 a3e48d573c644e85534ac56cab55f37a1828de65f5a18f6e01a1b98c2fb49c11 --manifest-sha256 c7c4e08b1550de854ae2626cd8b886252971ea6be6f68468098c1c45ef0e7f3e
~~~

All five commands exited zero. Watch 34/34, restart controls 4/4 and restore controls 6/6 passed. Replay returned seven verified synthetic dates, no alerts, hold false and restore_verified false. The saved pricing package matched 803 compiled classes and 155 served files with 132 of 171 routes listed. [WI121](../user/WI-20261220-ATS-121-summary.md) separates two excluded pilot paths from the 37 review items. Preliminary source searches with shell braces or wildcard paths failed under PowerShell. Explicit file paths and ripgrep directory filters resolved those lookups.

For a separate runtime WI, [WI135 reproduction](WI-20261220-ATS-135-evidence-pack.md#reproduction) uses `python -B -u scripts/validation/sales_read_restart.py` and `python -B -u scripts/validation/sales_control_restore.py` with Windows MySQL 8 tools, Java 17, cached dependencies and FFmpeg. Preserve the exact matched package before other builds and serialize port use. Neither runtime command ran in WI003.

## Risks and rollback

Withdraw only the two documents for this review. Any recovery exercise needs one authorized scheduler, independently recoverable keys and receipts, frozen writes or a tested consistency boundary, and reconciliation of erasure and outbound claims. [WI103](../user/WI-20261220-ATS-103-summary.md) distinguishes rollback before erasure from recovery after new writes. Preserve newer transactions and deletions, keep dispatch held on ambiguity and verify compatible software, schema and obligations before resuming. Real alert receipt, a seven-day independent observation, operating limits and recovery targets remain unverified.
