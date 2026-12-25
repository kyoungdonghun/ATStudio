# Evidence Pack · WI-20261225-ATS-024

## Summary

On 2026-12-25 KST, qa-integ exercised the directly confirmed PC15 checkout through Chrome and disposable MySQL on Windows. The synthetic trial retained its original protected two-unit claim after confirmed cleanup and rejected a new session. External execution remains closed.

## Scope / DoD check

- [x] Simulate the KST date and two confirmations for one consenting adult, individual STANDARD monthly KRW 9,900 TEST once, one verification and one receipt.
- [x] Use an offline exchange and inert enrollment. Keep approval and credential copies and monthly SQLite out of the direct route.
- [x] Check the stopped database, comparison, separately confirmed local disposal, anonymous claim and replay refusal.
- [x] Repeat the earlier ledger checkout in a separate disposable fixture and verify standalone JAR readiness.

## Reference documents

The [handoff](WI-20261225-ATS-024-handoff.md) supplies qa-integ context under `.claude/config/context-injection-rules.json` for [REQ008](../user/REQ-20261225-ATS-008.md).

| Tier | Injected references | Purpose |
| --- | --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope, engineering and evidence |
| 1 | docs/policies/{security-policy,quality-gates}.md | Protected records and bounded checks |
| 2 | docs/current-operations.md, [REQ004](../user/REQ-20261225-ATS-004.md), [WI019](WI-20261225-ATS-019-evidence-pack.md), [WI021](WI-20261225-ATS-021-evidence-pack.md) | Historical coverage and operating limits |
| 2 | scripts/nhn_mail/{pc_approval.py,pc_disposition.py,PC-LAUNCHER.md,pc_launcher.py}, scripts/validation/sales_pc | Session, mail and cleanup contracts |

## Evidence pointers

- [WI022](WI-20261225-ATS-022-evidence-pack.md) covers direct review, private prompts with synthetic inputs, KST rollover and claim identity. Its operator test intercepts the session before dispatch. [WI023](WI-20261225-ATS-023-evidence-pack.md) covers seal separation, claim loss, mutation and partial cleanup.
- [Launcher tests](../../scripts/nhn_mail/test_pc_launcher.py) lines 25–47 defer the legacy SQLite fixture and check closed commands. Lines 520–626 share the Chrome checkout across two explicitly selected modes. The direct test calls the actual confirmation function, supplies synthetic enrollment and uses a disposable Windows ACL. It blocks the network bridge, merchant lookup, legacy review and ledger fixture.
- The direct exercise observed one simulated issuance, one charge and one receipt marker. The independent offline counter remained exactly `POST 1`, `POST 10` through cleanup and replay refusal. The disposal operator used a simulated review pin, console and separate confirmation. The retained claim matched its original file identity and digest. Only the day, release, measured fingerprint and units are sealed in the claim.
- [Guide](../../scripts/nhn_mail/PC-LAUNCHER.md) and [summary](../user/WI-20261225-ATS-024-summary.md) distinguish these rehearsals from live validation.

## Commands and outputs

The working tree was on main based on `7d43950e674e2e102cf665109a9c1bd790fe47d3` with local changes. Python 3.14.3 ran the launcher suite from the repository root. Follow [local checks](../../scripts/nhn_mail/PC-LAUNCHER.md#local-checks) with exclusive loopback ports 19125, 19412 and 19413. Keep opt-in off for all other suites.

`python -I -S -B scripts/nhn_mail/pc_launcher.py --fingerprint` returned `aee0507accd2d726ff499fd093726433f145b8fc039fbb74b711bb293d11c512` before and after the opt-in suite. The aggregate includes both the launcher and direct confirmation tests. It applies to these working bytes only. `Get-NetTCPConnection -State Listen -ErrorAction Stop` filtered to the three ports returned zero listeners before and after. The launcher suite exited 0 in 222.487 seconds.

## Tests

| Owner | Command | Passed | Skipped |
| --- | --- | ---: | ---: |
| MA | `python -I -S -B scripts/nhn_mail/test_pc_approval.py -v` | 10 | 0 |
| MA | `python -I -S -B scripts/nhn_mail/test_pc_once.py -v` | 5 | 0 |
| pg | `python -B scripts/nhn_mail/test_pc_disposition.py` | 25 | 0 |
| qa-integ | `python -I -S -B scripts/nhn_mail/test_pc_launcher.py -v` with opt-in | 22 | 0 |
| MA | In scripts/nhn_mail, `python -B -m unittest test_trial_faults test_package_reservations test_pc_candidate` | 46 | 0 |
| MA | `python -B -m unittest scripts.validation.sales_pc.test_edge scripts.validation.sales_pc.test_pc_mail scripts.validation.sales_pc.test_pc_operator` | 24 | 1 |
| **Total** | **Distinct cases** | **132** | **1** |

Only the historical `test_pc_operator` opt-in was skipped. The two current Chrome cases and standalone JAR all ran serially. The staged JAR started with inert TEST values, passed capability checks and left orders, agreements, verification tokens and notices empty. Chrome used candidate classes through SalesPcRehearsal. No repeat runs count toward the total.

## Risks / rollback

The local run cannot establish project ownership, actual free capacity, billing, participant consent, delivery, payment or recovery after machine rollback. The public review pin is absent. Never derive authority from the current measurement. The [B2 restrictions](../../docs/current-operations.md), backup policy and both original download blocks remain in place. No provider action, private trial data, production change, cost or Git write was involved.

To withdraw the candidate, keep the switches closed and retire WI022–024 together. Preserve prior approvals, ledgers, claims and all uncertain state. Do not retry a lost result or interrupted disposal. WI024 blocks no successor in REQ008. Independent review and any external activation remain separate.
