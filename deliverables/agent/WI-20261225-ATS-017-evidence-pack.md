# Evidence Pack · WI-20261225-ATS-017

## Summary

2026-12-25 KST · pg · Windows · Python 3.14.3. Reproduced premature disposal when the monthly reservation record was missing or changed. Bound the separate disposal decision to the original two-unit TRIAL allocation.

## Scope / DoD check

- [x] Check the enrollment, two distinct accepted submissions, stopped snapshot and protected trial copies before sealing.
- [x] Require the retained two-unit claim and a separate explicit confirmation before disposal. Hold uncertain or interrupted outcomes.
- [x] Verify the surviving consumed marker, constant anonymous summary, lock, completion marker, shared pin and unchanged monthly ledger using temporary records.

## Reference documents

The [WI017 handoff](WI-20261225-ATS-017-handoff.md) for [REQ005](../user/REQ-20261225-ATS-005.md) supplies this pg review under `.claude/config/context-injection-rules.json`.

| Tier | Injected context | Purpose |
| --- | --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope, standards and evidence |
| 1 | docs/policies/{security-policy,quality-gates}.md | Privacy and bounded tests |
| 2 | docs/current-operations.md, deliverables/user/REQ-20261225-ATS-004.md, [WI015](WI-20261225-ATS-015-evidence-pack.md) | Existing decisions, approved trial limits and integration |
| 2 | scripts/nhn_mail/{pc_approval.py,pc_disposition.py,PC-LAUNCHER.md,pc_launcher.py}, scripts/validation/sales_pc | Claim, lock, shutdown and cleanup contracts |

## Evidence pointers

- [WI014](WI-20261225-ATS-014-evidence-pack.md) supplied the baseline. The two starting SHA-256 values matched its recorded source and test hashes. The prior test used a byte sentinel in place of a quota database.
- [pc_disposition.py](../../scripts/nhn_mail/pc_disposition.py) lines 43–91 bind a read-only WI016 claim verification, validated plan, device and file identity, and exact consumed ledger digest to the protected v2 comparison. The original allocation month determines the canonical filename. Earlier seals without this evidence stay on hold.
- Lines 93–116 check the WI018 caller's actual book against the approved ledger identity, day, binding and recipient. Lines 119 onward recheck the evidence under the lock around the exact confirmation phrase, after database removal and before retiring the comparison record. No reservation, new activation or current-day authorization occurs during disposal.
- [test_pc_disposition.py](../../scripts/nhn_mail/test_pc_disposition.py) lines 27–114 use a disposable SQLite allocation and inspect the surviving records. Lines 115–216 cover missing, restored, byte-identical replacement and altered ledgers, interruption, obsolete seals, enrollment differences and missing or stale shutdown evidence. Lines 217 onward exercise protected copies, mail records, markers and replay refusal.

## Commands and results

- `git status --short --branch` and `git rev-parse HEAD` showed a modified main working tree at `afb433e34ebea67ddfdf62ff10001be7868d4d8e`. The candidate files were untracked. The commit alone does not identify the tested code.
- Before the correction, `python -I -S -B -` used a fresh WI014 DispositionTest setup for each case. Remove the temporary sentinel before record(), change it before dispose(), or remove it in the confirmation callback. Each case returned MATCHED_LOCAL_CLEANUP_COMPLETE and removed the temporary database. No real enrollment or ledger was involved.
- `python -I -S -B scripts/nhn_mail/test_pc_disposition.py -v` passed 16 checks in 3.903 seconds. After adding the shutdown regression and strengthening completion assertions, 17 of 17 passed in 4.855 seconds with exit 0. These tests use Windows CurrentUser DPAPI and file locks, a simulated stopped tree and a substitute for owner checks.
- A separate `python -I -S -B -` check rooted op.private_root in a TemporaryDirectory, created a disposable private parent via op.reserve, supplied that parent to DispositionTest.setUp and restored the actual db.owner with a counting wrapper. record() followed by a separately confirmed dispose() passed with 37 actual owner checks, completed status, unchanged quota bytes and preserved parent marker. No fixed ports or MySQL processes were used.
- `Get-FileHash -Algorithm SHA256` measured the focused run below. WI019 owns final aggregate and integrated verification.

| File under scripts/nhn_mail | SHA-256 |
| --- | --- |
| pc_disposition.py | 5129A0B765E1C8B63437691083671EA8DF798E957A7FEA79079BB92C01C33AB2 |
| test_pc_disposition.py | 9E46CE40CDB1FD2B100267CD3A4D3709DA376142AC3DA074EEA4FDE198250E8E |
| pc_approval.py (WI016 dependency) | 5255234E4F044A5FD461BF10BF52BCE6D145FE3259BA76AE6280A3F1A716C466 |

## Risks / rollback

The private Windows account and cooperating exclusive lock remain assumptions. Multi-file deletion can stop partway through. Preserve every remaining record, including disposing, the consumed marker and the quota claim, and reconcile manually without retry. Withdrawal means keeping external entry closed and withdrawing this candidate together with the WI016 and WI018 interfaces. Do not downgrade or recreate existing seals. Local removal provides no proof of physical erasure, backup or provider retention, real inbox receipt or production behavior. No customer data, real credentials, external calls, purchases, costs, backup changes or Git writes were used.
