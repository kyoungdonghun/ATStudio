# PC15 single-trial review · 2026-12-25

**The revised Windows launcher passed its local review. Real execution and disposal remain closed.** Across [REQ009](REQ-20261225-ATS-009.md), 145 distinct tests passed. One historical browser test was skipped. All four current integration tests ran.

## What changed

The gateway could forward signup twice, although the application had its own guard. It now forwards one attempt and checks the response for the designated individual before billing. The launcher also checks the original consumption record before copying and starting the application, and stops when it finds conflicting SQLite files.

Cleanup could remove more records or report completion if evidence changed during database removal. Both routes now check the remaining evidence again before deleting further files. Removal can still be partial. Preserve every remaining record after an interruption. Do not retry.

## What the Windows tests showed

| Synthetic case | Observed outcome |
| --- | --- |
| Direct checkout | Chrome and MySQL completed one individual STANDARD monthly KRW 9,900 TEST purchase. The offline exchange recorded one verification and one receipt. Repeating the comparison response kept all files. Separate confirmation removed the trial data and retained the original two-unit record. Restart was refused. |
| Lost receipt response | The simulated charge and subscription remained valid. The receipt stayed unknown. No further submission or lookup occurred. Attempts to restart or dispose of the trial left the retained files unchanged. |
| Earlier ledger checkout | The same successful checkout worked with the existing monthly ledger. Consumption survived cleanup. |
| Standalone JAR | The staged application started with inert keys, passed capability checks and left order, agreement, verification and notice tables empty. |

The Chrome cases used the candidate classes with simulated payment and mail services. The test harness discarded each temporary fixture after checking it. No participant, real key, provider request, charge or inbox delivery was involved. These checks cannot establish free quota, actual cost or consent. The public review file remains absent.

This review made no changes to the [B2 pilot](../../docs/current-operations.md), original download blocks or backup settings. The PC15 launcher excludes general signup, commercial sales and Toss LIVE. B2 signup is separate. This review did not check live service status.

See the [operator guide](../../scripts/nhn_mail/PC-LAUNCHER.md) and [test evidence](../agent/WI-20261225-ATS-027-evidence-pack.md).
