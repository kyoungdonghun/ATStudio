# Evidence Pack · WI-20261225-ATS-011

## Summary and scope

2026-12-25 KST · se · Windows PC · Corrected review, request timing, submission identity and retention reporting. **External entry remains closed.** WI012 owns the independent fixed-port integrations.

- [x] Address the [WI009](WI-20261225-ATS-009-evidence-pack.md) and [WI010](WI-20261225-ATS-010-evidence-pack.md) findings with isolated synthetic regressions.
- [x] Preserve the single adult, one individual STANDARD monthly KRW 9,900 TEST order and two-message limit, the historical review, denied routes, reservations and user data. No external or private provider input, billing, mail, scheduling, Git write or trial disposal.

## Reference documents

[Handoff](WI-20261225-ATS-011-handoff.md) · se · required tiers 0 and 1 · .claude/config/context-injection-rules.json.

| Tier | Context | Reason |
| --- | --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | MA-injected scope, change and reporting requirements |
| 1 | docs/policies/{security-policy,quality-gates}.md | Privacy and validation limits |
| 2 | [Operations](../../docs/current-operations.md), [REQ](../user/REQ-20261225-ATS-003.md), [WI008](WI-20261225-ATS-008-evidence-pack.md), [PC guide](../../scripts/nhn_mail/PC-LAUNCHER.md), [launcher](../../scripts/nhn_mail/pc_launcher.py), [sales PC](../../scripts/validation/sales_pc) | Existing candidate, evidence and lifecycle |

## Evidence pointers

1. WI009 found a discarded late review and missing simulation inputs. Launcher lines 24–81 now measure 37 files plus the Java executable, including the launcher tests, SalesPcRehearsal.java, OfflineBridge.java, TrialExchange.java and trial_faults.py. All four fixture dependencies have individual expected hashes. Lines 225–268 bind the same enrollment, reviewed set, recipient and KST day before the JAR copy and again before launching the verified private copy. In [test_pc_launcher.py](../../scripts/nhn_mail/test_pc_launcher.py) lines 88–140 a changed record before copy leaves no copy, a later change retains the synthetic reserved copy, and neither reaches the process mock.
2. WI010 could forward a confirm with 106 seconds remaining despite the 110-second requirement. [edge.py](../../scripts/validation/sales_pc/edge.py) lines 205–223 now delegates the final send on the same checked socket. The base method performs the original request. Launcher lines 137–179 and 336–356 recheck the active participant, current approval and budget immediately before signup and billing sends. Billing additionally rechecks the accepted token and 110-second window. Participant return, interruption, expiry or guard failure closes further admission. Tests lines 183–267 use an in-memory handler, pass the initial 111-second case and advance five seconds in the mocked capabilities GET. The resulting confirm is held, no POST reaches the mock and no replay proceeds. Active control permits exactly one POST. Signup also refuses closure and revocation without requiring an earlier verification.
3. WI010 showed that both generic fixture submissions could share one provider identity. Launcher lines 196–217 read protected attempts and their correlated results under the original lock before and after participant acknowledgement. Reused attempt or grouping keys, ambiguous duplicate pairs, conflicting observations and result changes block a match. Tests lines 268–311 include identical and absent sequence cases. The Chrome test at lines 342 onward substitutes the existing TrialExchange command for the offline worker in test scope only, requires distinct records and verifies an independent ordered POST counter. The original OfflineBridge.java is unchanged.
4. The [guide](../../scripts/nhn_mail/PC-LAUNCHER.md) distinguishes a matched retained database from final authorized disposal and anonymous completion. The final acknowledgement may wait after the three services stop while MySQL remains open. The status remains consumed. The candidate creates no cleanup marker. Align a separately authorized disposal procedure with the participant notice before enrollment.

## Commands and tests

- `git rev-parse HEAD`, `git status --short -- scripts/validation/sales_pc scripts/nhn_mail`, `git diff --check -- scripts/validation/sales_pc/edge.py` showed main afb433e34ebea67ddfdf62ff10001be7868d4d8e, the three existing untracked WI008 files and a small tracked edge change with clean whitespace.
- With ATS_PC15_LOCAL_SYNTHETIC set to 0, `python -I -S -B scripts/nhn_mail/test_pc_launcher.py -v` passed **15** unit checks and skipped the two fixed-port tests as assigned. `python -B -m unittest -v scripts.validation.sales_pc.test_edge` passed **7** legacy edge checks on ephemeral loopback ports.
- Separate `python -I -S -B -` probe with scripts/nhn_mail on the import path used an isolated temporary mail directory, a TRIAL Approval at synthetic KST noon, PcMail.trial with a SQL verdict of one and the two MailTest.message fixtures. Patch Bridge._command to raise and substitute the command from trial_faults.exchange(0, "ok", counter) on the offline class, as in the dedicated Chrome test. After both deliveries, submissions returned distinct accepted records. Both explicit simulated lookups matched. The same records survived rechecking and the counter contained exactly POST 1, POST 10, GET 1, GET 10. No real exchange or lookup.
- `python -I -S -B scripts/nhn_mail/pc_launcher.py --run` returned only PC15 NHN HOLD and exit 2. The same command with `--fingerprint` returned `f003f61f41a20662a01363161ae98c8b8d71812d85839953f006ffef92c67f9c`. This supersedes the WI008 measurement for these changed files. It confers no authorization.
- `Get-FileHash` measured launcher `040de03a62ead1486c350b4574ae34b3e6abcf357e5c47757800e1dadbb4fd4e`, tests `baa95546e8212ebf56edff31a17cc7afaad011a8caa1eddc06502622a2225676`, edge `fd06537f011bd125a44387fb0cc44b70c12c290e35350e0ac7abd56ea3826ac9`. Historical reviewed.sha256 file bytes still hash to `b8a7e116b575f32dea7a280eadc4e6931771ed4497d8117f5f9142fe57e20c2d`. The changed edge would also change any aggregate including its bytes. Do not refresh the old approval.

## Risks, rollback and follow-up

Disable candidate use to withdraw the change. Revert only the isolated edge send method and WI011 changes in the three WI008 files if necessary. Retain all original records, claims and approvals. The protected reader is still absent. No actual provider, payment, participant or delivery path was verified. Do not retry a dispatched request with an unknown result. WI012 follows with independent integration and the consolidated summary.
