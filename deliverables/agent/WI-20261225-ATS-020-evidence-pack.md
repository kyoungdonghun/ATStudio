# Evidence Pack · WI-20261225-ATS-020

## Summary and scope

- [x] Prepared the [readiness sheet](../user/WI-20261225-ATS-020-summary.md) under [REQ006](../user/REQ-20261225-ATS-006.md). This pack and the sheet are the two docops outputs.
- [x] Mapped the approval fields, limits and stop conditions. External entry remains closed. No downstream WI in this REQ.

## Reference documents

[Handoff](WI-20261225-ATS-020-handoff.md) for docops, documentation task, required tiers 0 and 1 under `.claude/config/context-injection-rules.json`.

| Tier | Injected pointers | Purpose |
| --- | --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope and reporting |
| 1 | docs/policies/{security-policy,quality-gates}.md | Private data and evidence |
| 2 | docs/current-operations.md, [REQ004](../user/REQ-20261225-ATS-004.md), [WI019](WI-20261225-ATS-019-evidence-pack.md) | Pilot and synthetic evidence |
| 2 | scripts/nhn_mail/{pc_approval.py,pc_disposition.py,PC-LAUNCHER.md,pc_launcher.py}, scripts/validation/sales_pc | Enrollment, launcher and retention |

## Evidence pointers, commands and results

MA observations on 2026-12-25 KST, read-only NHN console and local Windows workspace.

- NHN `/billing/payment-method` showed no payment method. Dashboard setup prompts alone cannot establish resource inventory.
- `python -I -S -B scripts/nhn_mail/pc_launcher.py --fingerprint` matched WI019 as recorded in the sheet. The registration PDF hash matched [WI001](WI-20261225-ATS-001-evidence-pack.md).
- `Test-Path` metadata only. Fixed PC15 run directory, both NHN trial DPAPI copies and December TRIAL ledger absent. Recipient and two Toss TEST pin files present. `Get-NetTCPConnection` showed zero listeners on 19125, 19412 and 19413 at inspection. These checks establish neither unused quota nor authority.

Docops used `git status --short --branch` and `git rev-parse HEAD` (main, local changes, `afb433e34ebea67ddfdf62ff10001be7868d4d8e`). Static review with `Get-Content` and `rg` covered pc_approval.py lines 12–18 and 99–155, package_runner.py lines 37–57 and pc_launcher.py lines 28 and 254–256. The trust function returns None. No runtime tests or external trial by docops.

## Tests

An inline `python -B -` static check resolved the relative Markdown links and compared the sheet against FLAGS, PINS values and the literal approval keys in the pc_approval.py syntax tree. All links resolved and all 21 fields were present.

## Risks and rollback

Recheck dated facts after owner registration. Do not infer protected values or create synthetic external records. Withdraw the sheet if superseded and retain evidence, prior approvals, ledgers and any uncertain state. No operational change to reverse.
