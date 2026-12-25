# Evidence Pack · WI-20261225-ATS-016

## Summary

2026-12-25 KST · cr · Windows · Python 3.14.3. Independent review reproduced two failures in the WI013 approval reader. The corrected reader holds an approval that expires during review and an incompatible SQLite ledger before the one-shot reservation.

## Scope / DoD Check

- [x] Check the reviewed artifact, KST day, one-adult STANDARD monthly KRW 9,900 TEST scope, recipient and merchant pins and both TRIAL units.
- [x] Verify prior usage and remaining free capacity across the allocation. Carry the independently pinned ledger identity into the enrollment and verify the retained claim without provisioning again.
- [x] Keep external entry closed. Only temporary synthetic records were used.

## Reference Documents (Tier 0-2)

The [WI016 handoff](WI-20261225-ATS-016-handoff.md) supplies the cr review context for [REQ005](../user/REQ-20261225-ATS-005.md). The cr role requires tiers 0 and 1 under .claude/config/context-injection-rules.json.

| Tier | Reference | Purpose |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope, code and evidence |
| 1 | docs/policies/{security-policy,quality-gates}.md | Private records, safe local reproduction |
| 2 | docs/current-operations.md, [REQ004](../user/REQ-20261225-ATS-004.md), [WI013](WI-20261225-ATS-013-evidence-pack.md), [WI014](WI-20261225-ATS-014-evidence-pack.md), [WI015](WI-20261225-ATS-015-evidence-pack.md) | Existing behavior and limits |
| 2 | scripts/nhn_mail/{PC-LAUNCHER.md,pc_approval.py,pc_disposition.py,pc_launcher.py,package_runner.py}, scripts/validation/sales_pc | Review, one-shot claim and disposition |

## Evidence Pointers

Local changes on main at afb433e34ebea67ddfdf62ff10001be7868d4d8e. The initial file hashes matched WI013. SHA-256 after the changes follows.

- [pc_approval.py](../../scripts/nhn_mail/pc_approval.py) lines 43–94 verify the three ledger tables, column names and types, key positions, integrity, sidecars, file identity, protected marker, allocation and exact two-unit event. The read-only verify_claim helper also works on a later disposition day. Lines 108–155 recheck the day after the slow checks and before returning credentials. Enrollment carries ledger_id for WI017 and WI018. SHA-256 `5255234e4f044a5fd461bf10bf52bce6d145fe3259ba76ae6280a3f1a716c466`.
- [test_pc_approval.py](../../scripts/nhn_mail/test_pc_approval.py) lines 71–187 cover the real disposable Windows claim lifecycle, paid-cost refusal, exact free boundary, prior spending, date rollover, incompatible schema, retained event drift, sidecars and identical-byte replacement. SHA-256 `7b0881b90661f19b5c3976364da53fa31b2bbfcac080e330aa76a16f7284f4b9`.

## Commands & Outputs

- `git status --short --branch`, `git rev-parse HEAD`, `python --version` and `Get-FileHash -Algorithm SHA256 scripts/nhn_mail/pc_approval.py,scripts/nhn_mail/test_pc_approval.py` established the local baseline and final source identities. Unrelated local changes remain.
- Before correction, a focused `python -I -S -B -` probe using the temporary ProtectedApproval fixture advanced the simulated KST day between the first check and credential release. The reader sampled the day once and returned the synthetic bridge. A separate mutation renamed holds.event to other and re-sealed the synthetic approval with the new ledger digest. Provisioning succeeded and Reservations.take then raised a SQLite error. Both corrected cases held before credentials or a reservation were returned. The regression tests retain both reproductions.
- A separate timing probe used TemporaryDirectory, patched private_root only, op.reserve for the temporary private parent and trial state, fixture, review, provision, book.take and a second review with time.perf_counter. CurrentUser DPAPI, actual Windows owner checks and the measured working files were enabled. One initial and one post-claim review took 3.291 s and 3.340 s before changes, then 3.304 s and 4.085 s on an intermediate integration tree. These samples exclude participant input, full gateway time and provider operations. WI019 owns final aggregate verification.

## Tests

`python -I -S -B scripts/nhn_mail/test_pc_approval.py -v` passed 10 of 10 in 28.265 seconds with exit 0. Unit tests substitute the fingerprint. Selected negative and accounting cases mock owner checks. The real ACL lifecycle and the separate timing probe used disposable paths. The allocation example counts one outside unit and five spent route units against eight total. Exactly two free units passed, one free unit and inconsistent usage failed. This checks arithmetic on supplied assertions only.

## Risks / Rollback

No provider account, actual usage, real credentials, trusted approval, payment, inbox, existing enrollment, fixed port or production path was accessed. A current trusted provider snapshot, exclusive writer and independent history remain prerequisites. A consistent rollback of the entire environment cannot be excluded by a local reader. No end-to-end timing guarantee follows from the two samples.

To withdraw, keep the entry closed and remove the WI017 and WI018 dependencies on verify_claim and ledger_id before reverting the paired WI016 changes to the WI013 baseline. Preserve all claims, historical evidence and uncertain outcomes. Do not replay a trial. WI019 owns integration and the user summary.
