# Evidence pack · WI-20261223-ATS-011

## Summary

Independent review on 2026-12-23 KST identified and corrected false acceptance of incomplete financial records, altered administrator history, changed projected rows and changed quoted table definitions. Work was limited to the synthetic migration and restore helpers.

## Scope and completion

- [x] Reproduce review findings without production data or provider calls.
- [x] Verify the generated roster before closure, retained history after closure, the transaction and independent readback before a receipt.
- [x] Run the two-instance recovery drill and negative controls. Keep admission closed on the replacement server.

## Reference documents

The [handoff](WI-20261223-ATS-011-handoff.md) supplied these pointers for role `cr`, local code review. Required tiers are 0 and 1 under `.claude/config/context-injection-rules.json`. Project ATS follows `.claude/config/workspace.json`.

| Tier | Input | Use |
| --- | --- | --- |
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` | Scope, testing and reporting |
| 1 | `docs/policies/{security-policy,quality-gates}.md`, `docs/architecture/system-design.md` | Isolation and evidence |
| 2 | `docs/index.md#current-decision-entry`, [REQ001](../user/REQ-20261223-ATS-001.md), [REQ031](../user/REQ-20261220-ATS-031.md), [WI121](../user/WI-20261220-ATS-121-summary.md) | Boundaries for ⑯ and ⑰ |
| 2 | [WI004](WI-20261223-ATS-004-evidence-pack.md), [WI005](WI-20261223-ATS-005-evidence-pack.md), `scripts/sales_migration/`, `scripts/validation/sales_control_restore.py` | Prior tests, hashes and independent review |
| 2 conditional | `.agents/skills/react-best-practices/AGENTS.md`, `docs/standards/frontend-standards.md` | No React work |

## Evidence pointers

1. The initial open fixture accepted a DONE registration without confirmation or an entitlement link. Replacing its reference with a charge-like string or changing a charged order's currency to USD also passed. [BillingAgreementApplicationService.java](../../src/main/java/com/atstudio/atstudio/service/BillingAgreementApplicationService.java#L291) records the local registration reference. [PaymentCommandTransactionService.java](../../src/main/java/com/atstudio/atstudio/service/PaymentCommandTransactionService.java#L947) and [PaymentOrder.java](../../src/main/java/com/atstudio/atstudio/entity/PaymentOrder.java#L260) bind the subscription and confirmation. [project.py](../../scripts/sales_migration/project.py#L164) now checks those fields and inconsistent failure evidence for both phases. A registration requires no payment row. An old scheduled date may remain after [cancellation and key cleanup](../../src/main/java/com/atstudio/atstudio/entity/BillingAgreement.java#L247). A retry or pending plan change is held.
2. [check_closure.py](../../scripts/sales_migration/check_closure.py#L13) checks the generated charge, refund marker and registration against their expected identifiers and values, including a pair changed to the same wrong amount. The baseline accepted a changed trial payment status. Separately, changing the retained administrator payment from REFUND to DONE with its timestamp unchanged still matched the previous preservation check, and the shared reconciliation query returned zero. [Lines 157–183](../../scripts/sales_migration/check_closure.py#L157) compare all fields for the retained row in each of four financial tables before projection. The REFUND marker is synthetic and proves no external refund.
3. Previously, a single local probe changed a track title, play count to 999, administrator nickname and likes immediately after COMMIT. The helper issued a receipt. [project.py](../../scripts/sales_migration/project.py#L315) now compares every projected row against the source with only the intended token and counter transformations. Counts and primary keys cover missing and extra rows. Both sides of COMMIT check all 12 copied tables, 48 empty tables, fresh trial control, reviewed recordings and the original launch record. An uncertain commit retains its reservation and withholds the receipt. [test_preclose.py](../../scripts/sales_migration/test_preclose.py#L125) exercises rollback and separate recording, title, counter and server-identity changes.
4. The old restore comparison returned equal definitions for distinct quoted comments containing a charset clause or a generator value. [sales_control_restore.py](../../scripts/validation/sales_control_restore.py#L34) now calls the existing [table parser](../../scripts/validation/sales_roundtrip.py#L38) over local SHOW CREATE results. The [shared parser](../../scripts/deployment/backup/online_restore.py#L96) recognizes the redundant utf8mb4 clause only in structural tokens. [test_sales_control_restore.py](../../scripts/validation/test_sales_control_restore.py#L27) checks quoted differences and changed generator values. No online restore operation was invoked.

## Commands and tests

Run from the repository root on Windows, Python 3.14.3, MySQL Community Server 8.0.45, fixture FFmpeg and offline Gradle. Each database test uses temporary loopback servers with generated identities and checked data directories. All results below belong to the reviewer's local runs.

| Command | Result |
| --- | --- |
| `python -B -u -m scripts.sales_migration.check_closure` | PASS before and after the retained-history check. Two generated accounts erased, one admin retained, six plans, two audio hashes, likes 1/0, next ID 42 and replay denied. |
| `python -B -u scripts/sales_migration/test_rehearse.py -v` | 6/6 in 350.968 s. [Closed-source checks](../../scripts/sales_migration/test_rehearse.py#L9) include valid registration with no charge, malformed registration, wrong currency, outstanding work, rollback and stale closure. |
| `python -B -u -m unittest -v scripts.sales_migration.test_preclose` | 7/7 in 312.744 s. The independent retained-history test below was added after this run started. |
| `python -B -u -m unittest -v scripts.sales_migration.test_preclose.PreClose.test_retained_refund_change_before_projection` | 1/1 in 61.798 s. A coherent but changed refund marker stops projection before reservation. |
| `python -B -u scripts/validation/sales_control_restore.py` | PASS and CLEAN before and after parser correction. The final run matched 62 sales tables, one launch table, row contents, generators and four files. All eight damaged copies, missing or altered proof, a different release and the replacement UUID were rejected. Original records stayed unchanged. |
| `python -B -m unittest discover -s scripts/validation -p 'test_sales_control_restore.py' -v` | 5/5 before the correction, 6/6 afterwards. |
| `python -B -m unittest discover -s scripts/validation -p 'test_sales_roundtrip.py' -v` | 6/6 shared comparison controls. |

The 35 pre-closure holds comprise 25 single-field changes, two foreign-owner links, three registration changes, one pair with matching incorrect amounts and four target or disposition cases. [The test](../../scripts/sales_migration/test_preclose.py#L9) compares 115 table checksums, generators, ledger and source files before and after each refusal. No Java login file, launch, destination files or receipt may appear.

Initial read-only searches using PowerShell wildcard arguments failed and were repeated with directory filters. A patch with mismatched test context made no change. A narrower patch applied successfully. The baseline false acceptances above were confined to disposable fixtures. A final local Python check parsed the six files with `ast.parse`, verified the listed hashes and document links, checked for trailing whitespace and applied the `scripts.sales_isolation.pack.scan` credential-marker pattern to the six files and both reports.

## Reviewed files

The [summary](../user/WI-20261223-ATS-011-summary.md) and this pack are the WI011 reports. Hashes below are SHA-256 of the six modified helper and test files. WI004, WI005 and WI002 identify the pre-review versions.

| File under `scripts/` | SHA-256 |
| --- | --- |
| `sales_migration/project.py` | `dad02e95d416b99d7ba7a11bd487efd818c958a50074a41cd698b0dc8c79a61f` |
| `sales_migration/check_closure.py` | `21a15b4ca83824f68f320c28b290f9921928243c1016bce2e1bcf6f1b8a396a5` |
| `sales_migration/test_preclose.py` | `18a65007bbefbebe5341f2d1436da28f647efbf5c61f4076550bf30fcc1524f8` |
| `sales_migration/test_rehearse.py` | `fafd96007b8fac9c8b45adea27dd3a96f3725b377810ba291be6032d2debd047` |
| `validation/sales_control_restore.py` | `3ab67066ec1becbdf7921a20f457e67aeb28f70077bb7f7cfd3aad918445dfd0` |
| `validation/test_sales_control_restore.py` | `3ee97daab9127fbaf68d84d4c7cbb1c851c09393054884014974122fb61464c5` |

## Risks and rollback

- The fixture assumes exclusive access, a frozen source and synthetic retirement and reconciliation statements. No external settlement verification, real closure, production migration, independent off-site recovery, JAR admission, schedule change or sales activation was tested or authorized. The fixture label `ats-local-18-20261220` identifies the simulated release only.
- The historical packaging mismatch belongs to separate work. The PC review fingerprint includes `project.py`. Recheck that identity before any separately approved run. This WI changed no pins or deployment artifacts.
- To withdraw this review's changes, stop the local drills and restore just the six listed files from their pre-review versions. Preserve earlier WI evidence, unrelated edits and any uncertain claim or receipt. Never clear or replay a real claim.
