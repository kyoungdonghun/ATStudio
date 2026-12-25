# Evidence Pack · WI-20261225-ATS-027

## Summary

The 2026-12-25 KST Windows review connected the direct operator to the Chrome checkout, added a lost receipt response case and checked both routes on the revised working tree.

## Scope / DoD check

- [x] Compare the prior integration tests with the direct operator and explain all simulated boundaries.
- [x] Retain the original two-unit claim after a matched cleanup and reject a new session.
- [x] Verify the committed synthetic payment and unknown receipt remain available for review after a lost reply. Reject restart and disposal without changing the retained tree.
- [x] Recheck the earlier ledger route, standalone JAR and disabled external commands. Consolidate non-overlapping results.

## Reference documents

The [WI027 handoff](WI-20261225-ATS-027-handoff.md) assigns the integration review to qa-integ under `.claude/config/context-injection-rules.json`.

| Tier | Injected references | Purpose |
| --- | --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope, engineering, evidence and terminology |
| 1 | docs/policies/{security-policy,quality-gates}.md | Data handling and bounded verification |
| 2 | docs/current-operations.md, [REQ009](../user/REQ-20261225-ATS-009.md), [WI024](WI-20261225-ATS-024-evidence-pack.md) | Operating limits and previous coverage |
| 2 | [WI025](WI-20261225-ATS-025-evidence-pack.md), [WI026](WI-20261225-ATS-026-evidence-pack.md), [local checks](../../scripts/nhn_mail/PC-LAUNCHER.md#local-checks) | Reviewed changes and integration procedure |

## Findings and evidence pointers

- [WI025](WI-20261225-ATS-025-evidence-pack.md) reproduced repeat signup forwarding at the gateway. The application had its own guard. The revised gateway consumes the first signup attempt and requires the expected HTTP 201 account before billing. The launcher checks the original claim before copying and starting the JAR. Orphaned current-month SQLite sidecars also hold the direct path.
- [WI026](WI-20261225-ATS-026-evidence-pack.md) reproduced improper completion and premature removal after the database was removed. The revised disposition code checks the original sealed bytes and rechecks all remaining mail and applicable copies before further removal. The eight focused tests failed before the change and passed after it.
- The [prior Chrome test](WI-20261225-ATS-024-evidence-pack.md) invoked confirmation and the shared session separately. It supplied its own enrollment and only exercised successful delivery. [test_pc_launcher.py](../../scripts/nhn_mail/test_pc_launcher.py) lines 537–579 now drive `once_operator` into the actual shared session. The wrapper adds only a synthetic SMTP capture to the session. Assertions check that the same claim reaches startup, the participant and reconciliation callbacks each run once, and the merchant dictionary is cleared on success and failure.
- Lines 581–603 and 605–715 check the full retained tree before and after refused actions. In the successful direct case, the comparison response alone could not authorize disposition. A separate simulated confirmation removed the disposable database and mail, retained the unchanged original claim and prevented another start. The previous ledger route also completed and retained consumption. Each successful checkout produced one synthetic issuance, charge and receipt marker.
- In the lost response case, [TrialExchange.java](../../scripts/nhn_mail/test/TrialExchange.java) line 69 discarded the receipt worker's reply after recording the simulated submission. [trial_faults.py](../../scripts/nhn_mail/trial_faults.py) lines 146–180 checked one committed KRW 9,900 order, one active subscription, one unknown notice and no refund or download. A matching protected attempt and `UNKNOWN` result remained, with no acceptance marker, comparison seal or match. The session reached reconciliation, stopped before inbox confirmation and refused both restart and disposition. The retained snapshot was unchanged. Only the test harness subsequently discarded this temporary fixture.
- All three browser cases recorded exactly `POST 1` then `POST 10` in the independent local counter. The direct cases used no monthly SQLite ledger or trial copies. Lines 494–523 separately exercised the actual staged JAR with inert keys, the original protected claim and no browser, verifying capabilities, empty order, agreement, verification and notice tables, and refusal to reuse the copied JAR. Lines 40–48 check closed commands. Line 371 prepares the successful signup prerequisite for the pre-existing isolated billing test.
- Updated the [guide](../../scripts/nhn_mail/PC-LAUNCHER.md) and [consolidated summary](../user/WI-20261225-ATS-027-summary.md). WI027 changes no launcher implementation.

## Commands and outputs

Windows, Python 3.14.3, local main working tree based on `7d43950e674e2e102cf665109a9c1bd790fe47d3`, with earlier local edits preserved. Follow the guide's isolated PowerShell steps at the repository root. Enable the opt-in only for the launcher suite. The Playwright Core module was already installed.

- `python -I -S -B scripts/nhn_mail/pc_launcher.py --fingerprint` returned `cfa74bfc0d72246b07ea130f2668b50938cd48ec5c79af959ea845aae53ca7f8` before and after the integration run. This measurement identifies the tested bytes only. The separate public review file was absent.
- `Get-NetTCPConnection -State Listen -ErrorAction Stop` filtered to ports 19125, 19412 and 19413 reported zero listeners before and after. The launcher suite exited 0 in 290.484 seconds.
- MA independently confirmed that `--once`, `--dispose-once` and `--run` each returned `PC15 NHN HOLD` with exit code 2 on the unactivated tree. MA found the same measurement and zero listeners on the three ports. Do not repeat these checks after activation.
- `Get-FileHash -Algorithm SHA256` for the launcher test returned `95f3c0b6ca4596603df410091abb7ae8649fad94122cdb1f1f071428e2fc8e94`. The five WI025 and WI026 source and test hashes matched their evidence. `git diff --check -- scripts/nhn_mail/test_pc_launcher.py scripts/nhn_mail/PC-LAUNCHER.md` passed.

## Tests

| Owner | Command | Passed | Skipped |
| --- | --- | ---: | ---: |
| cr | `python -I -S -B scripts/nhn_mail/test_pc_once.py -v` | 7 | 0 |
| pg | `python -I -S -B scripts/nhn_mail/test_pc_disposition.py -v` | 35 | 0 |
| MA | `python -I -S -B scripts/nhn_mail/test_pc_approval.py -v` | 10 | 0 |
| qa-integ | `python -I -S -B scripts/nhn_mail/test_pc_launcher.py -v` with opt-in | 23 | 0 |
| MA | In scripts/nhn_mail, `python -B -m unittest test_trial_faults test_package_reservations test_pc_candidate` | 46 | 0 |
| MA | `python -B -m unittest scripts.validation.sales_pc.test_edge scripts.validation.sales_pc.test_pc_mail scripts.validation.sales_pc.test_pc_operator` | 24 | 1 |
| **Total** | **Distinct cases** | **145** | **1** |

The seven focused launcher checks and eight focused disposition cases are included once. The only skip was the historical [test_retained_mysql_and_browser](../../scripts/validation/sales_pc/test_pc_operator.py#L192). All four current launcher integration cases ran serially.

## Risks / rollback

The direct Chrome tests substitute the review value, terminal, provisioning, merchant lookup, process supervision, participant and application startup. They use candidate classes through SalesPcRehearsal with a simulated payment service, an offline address and an offline Java exchange. The address skips external routing validation. WI025 tests synthetic private prompts and pin comparisons separately. No live sender, participant, merchant, inbox, quota, billing or machine recovery was verified. No external submission, real cleanup, pin installation, Git write, pilot, backup or download change occurred.

Keep execution closed if withdrawing the candidate. Revert only WI027 test and guide changes together with the paired WI025 and WI026 corrections if necessary. Preserve earlier local edits, records and all uncertain state. Disposition can partially remove files and a code rollback cannot recover deleted data. Never recreate consumption or resume an interrupted cleanup. WI027 blocks no successor under REQ009.
