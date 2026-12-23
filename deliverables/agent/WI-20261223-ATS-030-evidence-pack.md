# WI-20261223-ATS-030 · Independent review of replacement and return

## Summary and scope

On December 23, 2026 KST, the independent reviewer (cr) corrected two reproducible gaps in [WI025](WI-20261223-ATS-025-evidence-pack.md) and repeated both local drills. [Handoff](WI-20261223-ATS-030-handoff.md) · [User summary](../user/WI-20261223-ATS-030-summary.md)

- [x] Check launch refusal, state drift before and after a write, recorded rights, shutdown and rollback using isolated fixtures.
- [x] Verify new rejection paths and repeat both pricing JAR checks on the final helper.
- [x] Leave deployment, application packages, sales access, schedules and operational data unchanged.

## Injected references

The handoff assigned review to cr with required tiers [0, 1] under `.claude/config/context-injection-rules.json`. The tag ATS comes from `.claude/config/workspace.json`.

| Tier | Document | Use |
| --- | --- | --- |
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` | Scope, tests and traceability |
| 1 | `docs/policies/{security-policy,quality-gates}.md`, `docs/architecture/system-design.md` | Local isolation and independent verification |
| 2 | `docs/index.md#current-decision-entry`, [approved REQ003](../user/REQ-20261223-ATS-003.md), [REQ031](../user/REQ-20261220-ATS-031.md), [WI121](../user/WI-20261220-ATS-121-summary.md) | Roadmap and exclusions |
| 2 | [WI025](WI-20261223-ATS-025-evidence-pack.md), [WI018](../user/WI-20261223-ATS-018-summary.md) | Prior results and exact pins |
| 2 conditional | React guidance in `.agents/skills/react-best-practices/AGENTS.md` and `docs/standards/frontend-standards.md` | No frontend change |

## Evidence pointers and changes

1. The previous temporary account stayed unlocked until disposal if the second check, startup or a request failed. [Boot](../../scripts/validation/sales_replacement.py#L171) now separates successful account creation from grants, locks the account in a finally block and checks the exact host. [Offline tests](../../scripts/validation/test_sales_replacement.py#L118) also simulate partial grants and a failed lock readback. An initial refusal never creates the account. An ambiguous creation is never retried.
2. Python accepted a floating-point generation number of 2.0. [Response checks](../../scripts/validation/sales_replacement.py#L223) require an integer and verify the second member's profile. [Preflight](../../scripts/validation/sales_replacement.py#L54) checks the synthetic grant against the quote, completed order, paid period, recording and current entitlement on both drills.
3. [Proof checks](../../scripts/validation/sales_replacement.py#L164) verify the one-use reservation and exactly one expected receipt location before and after withdrawal. [The return gate](../../scripts/validation/sales_replacement.py#L339) compares the restored data to the original, except the automatic users.updated_at changes during login and logout. After logout a second digest includes those timestamps. [Regression cases](../../scripts/validation/test_sales_replacement.py#L161) cover altered proof files and the scope of that timestamp exception.
4. [Fault injection](../../scripts/validation/sales_replacement.py#L362) changes only the disposable replacement's synthetic entitlement after HTTP 503, application shutdown and account lock. Each conditional update checks the server UUID, order and previous state and requires one affected row. Both license validation and reversal refused the revoked state. The harness reversed only the known test mutation, verified all rows and files again and rechecked the original before discarding the target.
5. [Archive harness](../../scripts/validation/sales_replacement_archive.py#L29) remained unchanged. Its independent sealed child used disabled passwords, no refresh hashes, SELECT grants and both MySQL read-only flags. No old write path was exercised.

## Test evidence

Windows and Python 3.14.3 on main at `7fec0b9010a6520ed86d68837b3e370bb53c867a` with existing workspace changes. All three original script hashes and both cached JAR hashes matched WI025 before edits. Neither cached package is attributed to the current HEAD. Both changed Python files were untracked at review time.

~~~powershell
Get-FileHash scripts/validation/*sales_replacement*.py,build/wi20261223-014-final/*.jar,build/wi135-final/*.jar
python -B scripts/validation/test_sales_replacement.py Admission.test_failed_gate_never_starts_application Admission.test_lock_after_startup_or_request_failure Reversal.test_wrong_owner_or_rights_held -v
foreach ($case in 'test_sales_replacement.py','test_sales_control_restore.py','test_sales_read_restart.py','test_sales_roundtrip.py') {
    python -B -m unittest discover -s scripts/validation -p $case
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
}
Get-Date -Format o
python -B -u scripts/validation/sales_replacement.py
if ($LASTEXITCODE) { exit $LASTEXITCODE }
Get-Date -Format o
python -B -u scripts/validation/sales_replacement_archive.py
if ($LASTEXITCODE) { exit $LASTEXITCODE }
Get-Date -Format o
@(Get-NetTCPConnection -State Listen -ErrorAction Stop | Where-Object { $_.LocalPort -in 18083,18084 }).Count
~~~

- Baseline 13/13. Before correction the three focused methods reported four failures, including two subtests. Three failures showed zero lock attempts and one accepted a float. All three methods passed immediately after correction. Final offline checks passed 17 + 6 + 10 + 6 = 39 in 0.134, 0.154, 0.067 and 0.057 seconds respectively. No coverage percentage measured.
- Two initial source searches failed due to PowerShell brace syntax and a literal Windows wildcard. Separate directory arguments and an rg glob corrected the searches. Neither involved a fixture write.
- Serial integration results below came from console output. Child logs and temporary credentials stayed inside the disposable contexts.

| December 23 KST | Scope | Listener seconds in order | Total seconds | Result |
| --- | --- | --- | --- | --- |
| 17:35:55–17:37:31 | Replacement then original | 17.182, 23.331 | 95.499 | PASS CLEAN |
| 17:37:31–17:38:33 | Current then archive | 19.350, 18.863 | 61.364 | PASS CLEAN |

The replacement matched 62 sales tables, the launch table, four files and a pending order. The original proof, a damaged attachment and cross-use of proofs were refused. Three users logged in and out. The owner saw license history, the other member received 404 for that license, and the admin catalog returned 403 to a member. A persisted login blocked return. Withdrawal gave an empty 503. The original served the track, plan list and the exact 351-byte MP3 range. Both sealed boots repeated those three public reads with unchanged fixture data. At 17:38:39 KST the final check found zero listeners on 18083 and 18084.

| Final artifact | SHA-256 |
| --- | --- |
| Changed `sales_replacement.py` | `8b055f9d8857b2468da5adcefe502bb5dc9c7dc92169d607e263083c480f87d0` |
| Changed `test_sales_replacement.py` | `f9cfceeff7697834d96c1fa07a9bf34460142aef008ee25cc79e68cf33908da4` |
| Unchanged `sales_replacement_archive.py` | `7020404b3a4f46387d6c4022946853c5359b7defb29cd4f743335c71c02bd087` |
| WI014 JAR | `74b12337b6163f620f2c291d2466ad38bfb017772eeb907258a9e1313a2e2c62` |
| WI135 JAR | `6b8968b1b30ceab3e9501d18f397dbced2ff259a6967a0377d5b761310a36c0a` |

## Risks, rollback and next step

Only synthetic data on one Windows host. No production backup or key recovery, host loss, concurrent orders, traffic switching, remote service, charge, mail, schedule, deployment or Git write. The uncertain commit case is mocked. A real change on the replacement still requires independent reconciliation. Listener timing does not establish a recovery target.

To retire this review change, reverse only the identified helper and test edits against the WI025 hashes. Preserve WI025, this evidence and unrelated work. No service or business-data rollback is required. Return these results to the integrated REQ003 evidence with stage ⑯ open.
