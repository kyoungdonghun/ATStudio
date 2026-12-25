# Evidence Pack · WI-20261225-ATS-012

## Summary and scope

2026-12-25 KST · re · Windows PC · Python 3.14.3. All 17 launcher checks passed with the two isolated integrations enabled. Across the seven test modules, 87 distinct checks passed and one historical opt-in check was skipped. **External execution remains blocked.**

- [x] Independently recheck the corrected WI011 files, the original duplicate evidence case and the separately staged WI008 archive.
- [x] Verify the synthetic participant, single KRW 9,900 monthly individual STANDARD TEST order, two messages, retained state, refusal of reuse and listener shutdown.
- [x] Consolidate the review in the [user summary](../user/WI-20261225-ATS-012-summary.md). Only this pack and that summary were added by WI012.

## Reference documents

[Handoff](WI-20261225-ATS-012-handoff.md) · re · regression verification · required tiers 0 and 1 under `.claude/config/context-injection-rules.json`.

| Tier | Injected context | Use |
| --- | --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Approved scope, quality and reporting |
| 1 | docs/policies/{security-policy,quality-gates}.md | Privacy and test boundaries |
| 2 | [Operations](../../docs/current-operations.md), [REQ](../user/REQ-20261225-ATS-003.md), [WI008](WI-20261225-ATS-008-evidence-pack.md), [guide](../../scripts/nhn_mail/PC-LAUNCHER.md), [launcher](../../scripts/nhn_mail/pc_launcher.py), [sales PC](../../scripts/validation/sales_pc) | Candidate identity and lifecycle |

## Evidence pointers and commands

- `git rev-parse HEAD`, `git status --short --branch`, `git diff -- scripts/validation/sales_pc/edge.py` and the corresponding `git diff --check` showed main at `afb433e34ebea67ddfdf62ff10001be7868d4d8e`, a clean whitespace check on the shared send method, the three untracked launcher files and unrelated changes. These results cover the working files. No Git write or older approval change was requested.
- `Get-FileHash` matched the [WI011](WI-20261225-ATS-011-evidence-pack.md) launcher, tests, edge and historical approval file digests. Staged JAR SHA-256 was `54bb69d5a4046e73866f8fef63b98394c7851bdae4ce39eedef0011ab78cf14b`. MA independently exported this commit with git archive and ran offline Gradle prepareSalesRelease in temporary storage. MA reported an identical JAR digest, entry names and contents. WI012 tested the staged copy.
- `python -I -S -B scripts/nhn_mail/pc_launcher.py --fingerprint` returned `f003f61f41a20662a01363161ae98c8b8d71812d85839953f006ffef92c67f9c` before and after the suite. A separate inline Python calculation hashed the 37 distinct listed paths and java.exe over sorted compact JSON and agreed. On these exact bytes `--run` printed only `PC15 NHN HOLD` and exited 2. The absent reader at launcher lines 220–222 stops the operator before provisioning. Do not use that switch to probe future enabled versions.

## Tests and outcomes

Using the two PowerShell variables in the [local guide](../../scripts/nhn_mail/PC-LAUNCHER.md), run `python -I -S -B scripts/nhn_mail/test_pc_launcher.py -v` once with exclusive loopback ports 19125, 19412 and 19413. **17 passed in 111.315 s, zero skips, exit 0.** Windows active TCP listener counts on these ports were zero before and after.

1. The 15 [unit checks](../../scripts/nhn_mail/test_pc_launcher.py) cover [WI009](WI-20261225-ATS-009-evidence-pack.md) approval drift before copy and process start, source identity and [WI010](WI-20261225-ATS-010-evidence-pack.md) timing and evidence errors. The final send occurs after the capability check on the same socket. Advancing a synthetic clock from 111 to 106 seconds before KST midnight blocked the confirm and replay. The active control forwarded once. The launcher also refused mismatched ownership, uncertain confirmation replay and changing acceptance evidence.
2. The Chrome integration used SalesPcRehearsal, a disposable MySQL database, synthetic Toss and the Java TrialExchange fixture. One signup, verification, login, ordered checkout and callback replay refusal completed. One issuance, one charge and one receipt acceptance marker were recorded. The exchange counter contained only POST 1 and POST 10 in order. Both simulated SMTP responses waited at least 13 seconds. The simulated inbox acknowledgement and ledger matched. The database closed with a match marker and consumed status, no completion marker and no second reservation. Only disposable test data was removed.
3. The separate JAR startup used inert TEST values and another isolated database. Capabilities passed with no SMTP or browser listener. Orders, agreements, verification tokens and notices all remained empty. A second archive reservation was refused.
4. **Independent WI010 reproduction after repair.** In `python -I -S -B -` add scripts/nhn_mail to the import path. Use PcTests.setUp with a temporary mail subdirectory and its original TRIAL offline bridge. Disable the network Bridge command and make compare_receipt fail if reached. Deliver both synthetic messages around three successful purchase steps using the fixture SQL verdict. Confirm four distinct attempt and grouping keys but the same request ID and sequence on both ACCEPTED results. Call reconcile before and after two simulated MATCHED lookups. Both UNCHECKED and SST1 observations now stopped with HOLD before comparison. Neither reached the network command or created a match marker.

MA reported 46 passes in test_trial_faults, test_package_reservations and test_pc_candidate, and 24 passes in test_edge, test_pc_mail and test_pc_operator with one older opt-in integration skipped. The total includes the 17 launcher checks once. Earlier overlapping runs and the extra reproduction are excluded.

## Risks, rollback and follow-up

The final console acknowledgement can still wait while MySQL is open after the other services stop. A match retains records for review. Establish a separately authorized disposition process consistent with the participant notice before enrollment. The historical approval remains unchanged and cannot approve the changed edge. No real enrollment, provider request, inbox delivery, merchant transaction, cost or production behavior was tested.

To withdraw the candidate, keep external entry closed and follow the bounded [WI011 rollback](WI-20261225-ATS-011-evidence-pack.md). Preserve all claims, approvals and original evidence. Never replay an uncertain submission. No subsequent WI is blocked by WI012 under this REQ.
