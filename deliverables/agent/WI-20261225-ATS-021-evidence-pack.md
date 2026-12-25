# Evidence Pack · WI-20261225-ATS-021

## Summary and scope

- [x] Reviewed B under [REQ007](../user/REQ-20261225-ATS-007.md) on Windows, 2026-12-25 KST. External execution remains closed.
- [x] Distinguished approval consumption from issuance, registration, ledger initialization and disposal in the [summary](../user/WI-20261225-ATS-021-summary.md). No successor in this REQ. MA owns publication.

## Reference documents

The [handoff](WI-20261225-ATS-021-handoff.md) records the docops inputs under `.claude/config/context-injection-rules.json`.

| Tier | Inputs | Purpose |
| --- | --- | --- |
| 0 | core-principles, development-standards, documentation-standards, glossary under docs/standards | Scope, evidence and terminology |
| 1 | docs/policies/security-policy.md and quality-gates.md | Privacy and validation |
| 2 | docs/current-operations.md, REQ004, [WI019](WI-20261225-ATS-019-evidence-pack.md), [WI020](WI-20261225-ATS-020-evidence-pack.md), [launcher guide](../../scripts/nhn_mail/PC-LAUNCHER.md), scripts/validation/sales_pc and modules below | Trial boundaries and implementation |

## Evidence pointers

All module references below are under `scripts/nhn_mail`.

- `pc_approval.py:97–169` reads protected files and returns a second read for provisioning. `pc_launcher.py:328–355` consumes that callback. Only `test_pc_approval.py:25–44` supplies the complete synthetic pair in this flow.
- `package_runner.py:64–127` exposes fixture creation and reservation. `pc_approval.py:43–96` requires an existing monthly ledger and checks the consumed claim. The fixture in `trial.py:138` uses a different path.
- `pc_launcher.py:37–45,75–82,254–265` measures the launcher itself and returns None for the independent approval digest. Embedding a new digest in the measured launcher after issuance would change the measurement bound by the approval.
- `pc_disposition.py:93–119` records the match and defines a separate disposal function. The call in `test_pc_launcher.py:574` supplies simulated confirmation. No operator command was found.

## Commands and results

- `git status --short --branch` and `git rev-parse HEAD` showed a modified main based on `afb433e34ebea67ddfdf62ff10001be7868d4d8e`. This review used working files.
- Reproduce the call-site review with `rg -n 'nhn-pc15-|nhn-trial-|trusted_digest|Reservations.fixture|\.dispose\(|\.seal\(' scripts/nhn_mail scripts/validation/sales_pc`. Compare tests with runtime files.
- MA requested whitespace normalization for publication. Python byte operations trimmed trailing empty lines in WI013–015 and WI020–021 handoffs and converted CRLF to LF in pc_disposition.py, test_pc_disposition.py, PC-LAUNCHER.md and WI014 evidence. No logic changed. This pack and the linked summary are new.
- After normalization, `python -I -S -B scripts/nhn_mail/pc_launcher.py --fingerprint` returned `4b5b7cbd234e2e7827a801edd69ff8a49d4376e6ec3fd6bb002dbcf4f4cbbe51`. The aggregate includes pc_disposition.py. WI019 and WI020 describe the earlier bytes. Neither fingerprint is an approval digest.

## Tests, risks and rollback

The MA confirmed the same working fingerprint before and after the local checks in the [launcher guide](../../scripts/nhn_mail/PC-LAUNCHER.md). The disposition suite passed 17/17. With synthetic integration enabled, the launcher suite passed 21/21 in 140.963 seconds with exit code 0. These results cover the normalized working files only.

Using staged sources and the same ignored artifacts, the MA measured `85d96c1dc2d968857d9851884b97f67fcae2b316fe71243eb1f63aada84985a0`. The only measured source differences were existing CRLF versus LF in `scripts/nhn_mail/trial.py`, `scripts/sales_migration/rehearse.py` and `scripts/sales_migration/project.py`. These files were left unchanged. Measure and retest the exact fresh checkout before enrollment.

Docops performed static inspection and measurement only. No private records, provider calls or payments were used. Withdraw this summary and pack if incorrect. Preserve prior evidence and all claims, ledgers and protected records. Revalidate any changed bytes before use. Never repeat uncertain effects.
