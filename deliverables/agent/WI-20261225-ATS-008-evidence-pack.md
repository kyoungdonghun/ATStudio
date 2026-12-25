# Evidence Pack · WI-20261225-ATS-008

## Summary and scope

2026-12-25 KST · se · Windows PC. Local launcher and synthetic integration passed. **External operation remains blocked.** No private enrollment, user input, actual mail, TEST merchant call, LIVE transaction, deployment, booking change or Git write by this WI.

- [x] Prepare a separate candidate for one consenting adult, one monthly individual STANDARD KRW 9,900 TEST order and two NHN messages. Preserve historical pins and denied paths.
- [x] Check exact package identity, verification before purchase, unknown outcomes, receipt agreement and isolated startup. Keep protected provisioning and any real run out of scope.

## Reference documents

[Handoff](WI-20261225-ATS-008-handoff.md) · se · .claude/config/context-injection-rules.json · required tiers 0 and 1.

| Tier | Context | Use |
| --- | --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | MA-injected scope, code, records and naming |
| 1 | docs/policies/{security-policy,quality-gates}.md | Access and evidence boundaries |
| 2 | [Operations](../../docs/current-operations.md), [REQ](../user/REQ-20261225-ATS-002.md), [WI006 summary](../user/WI-20261225-ATS-006-summary.md), [PC contract](../../scripts/nhn_mail/PC.md), [WI005](WI-20261225-ATS-005-evidence-pack.md), [WI006](WI-20261225-ATS-006-evidence-pack.md) | PC candidate identity, prior delivery and current exclusions |

## Evidence pointers

- [Launcher](../../scripts/nhn_mail/pc_launcher.py) lines 21–111 measure public artifacts and validate enrollment. Lines 114–153 bind the purchase SELECT to the approved participant and check both acceptance journals. Lines 156–229 prepare the exact executable, restricted child environment, designated TEST prompts and existing bounded participant instructions. Lines 231–295 reserve the original single-use state, lock it, claim both units before SMTP and drain the authenticated relay and guarded browser edge. No external enrollment can currently be returned.
- [Tests](../../scripts/nhn_mail/test_pc_launcher.py) use temporary fixtures, existing offline Java transport and a synthetic Toss harness. [Runbook](../../scripts/nhn_mail/PC-LAUNCHER.md) gives local commands, artifact preparation and the missing private provisioner contract. [User summary](../user/WI-20261225-ATS-008-summary.md) records the remaining gates.
- `git status -sb` and `git rev-parse HEAD` showed main starting at 7ab758e and ending at afb433e34ebea67ddfdf62ff10001be7868d4d8e during the parallel A–E publication. The launcher and tests are separate working files. `git diff --name-only HEAD -- scripts/nhn_mail scripts/validation/sales_pc` returned no tracked changes. No prior review file or pin was edited.
- `Get-FileHash` verified the WI005 final archive in its existing scratch directory before an exclusive copy to ignored `build/WI-20261225-ATS-008/build/sales-pc-java/libs/ATStudio-0.0.1-SNAPSHOT-sales-release.jar`. The staged SHA-256 is `54bb69d5a4046e73866f8fef63b98394c7851bdae4ce39eedef0011ab78cf14b`. The main offline archive remains `2ebbbb2b5ee5db1fe0ff8357c62035d4f5ae44dbf1118ac0c6e7d82e3d1fc98e`. The SENS operator still requires b35f382b…. The current filter source digest matches WI005. WI008 reused the measured build. The fresh export recipe in the runbook was not rerun.

## Commands and tests

1. `python -I -S -B scripts/nhn_mail/pc_launcher.py --fingerprint` returned `0ad8c831f0c1d3eb97b4305481975e57607006f7da7b237c45f8d16e657068d8` before and after the successful integration run. The launcher file SHA-256 is `a9e47cef0ebeb8dd47d24ae90964efd5914b4859427cd6e716bbfcbffd717219`. The public measurement is not approval. With this exact source, `--run` returned only `PC15 NHN HOLD` and exit 2 before loading private inputs.
2. The initial dedicated test ran seven unit checks successfully. Its first synthetic integration failed before application startup because an overly broad fixture root override also redirected the SalesPcRehearsal.java lookup. Limited that override to the package inspection. Each run used a fresh disposable fixture. No external or ambiguous action was repeated.
3. With the two synthetic test variables in the [runbook](../../scripts/nhn_mail/PC-LAUNCHER.md), `python -I -S -B scripts/nhn_mail/test_pc_launcher.py -v` passed nine checks in 113.724 s. The Chrome run exercised one signup, verification, login, three ordered checkout steps, callback replay refusal, one mock issuance and one mock charge. The captured verification and receipt passed the offline Java worker, including two SMTP delays of at least 13 seconds each. The retained MySQL proof matched the reported order. The stopped fixture snapshot, reservation reuse refusal and closure of ports 19125, 19412 and 19413 passed. Only the test fixture discarded these records after inspection.
4. The second integration in that run started the candidate JAR directly using inert TEST keys and a different disposable database. A loopback capabilities GET passed without SMTP or browser listeners. Orders, agreements, verification tokens and notices remained empty. A second archive reservation failed as expected.
5. Added a synthetic operator callback test and tightened unit fixtures without changing the launcher or integration tests. Repeated the command without opt-in. **Eight unit tests passed, two integrations skipped by design**, yielding ten distinct checks across the runs. The operator test mocks protected review, prompts, merchant input and session dispatch. The full browser test uses fixture credentials and simulated inbox acknowledgement. Neither result demonstrates provider or human behavior.

## Risks, rollback and follow-up

The private review and provisioner remain absent. They require a separately reviewed change, trusted local setup, verified NHN billing, sender, usage, free capacity and ledger, TEST merchant and recipient pins, designated adult consent and explicit authority. Recompute the aggregate after any change. External receipt and provider state remain unknown. A future real session must preserve both matched and uncertain records pending separately authorized reconciliation. Do not delete claims or retry.

To withdraw this candidate, exclude the three new files under scripts/nhn_mail and the isolated build copy. Preserve prior WIs, operator state and all existing packages. No later WI is blocked by WI008 in this REQ. Independent review should follow before provisioning.
