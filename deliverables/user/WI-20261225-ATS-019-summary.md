# PC15 NHN launcher review · December 25, 2026 KST

**The local review is complete. External execution remains closed.** The Windows launcher stopped before reading private inputs. No actual signup, mail, Toss transaction, customer record deletion or cost occurred.

The [REQ005](REQ-20261225-ATS-005.md) review found and corrected three groups of issues.

| Area | What changed |
| --- | --- |
| [Approval](../agent/WI-20261225-ATS-016-evidence-pack.md) | An approval that expires during review or a ledger with incompatible fields now stops the trial before reservation. Available free units must cover the remaining monthly allocation. |
| [Execution](../agent/WI-20261225-ATS-018-evidence-pack.md) | The launcher checks the original reservation, holds late requests, and rechecks approval before each mail submission and after database shutdown. |
| [Local cleanup](../agent/WI-20261225-ATS-017-evidence-pack.md) | A missing or changed reservation now blocks cleanup. Separate confirmation requires the original two-unit claim, stopped database, mail evidence and both protected trial copies to match. |

**118 distinct tests passed.** The [final Windows checks](../agent/WI-20261225-ATS-019-evidence-pack.md#tests) covered 10 approval, 17 cleanup, 21 launcher and 70 related cases. One older optional integration test was skipped. Both current integration tests passed. The measured files matched before and after the run.

The Chrome and MySQL rehearsal used synthetic Toss and two offline mail exchanges. It retained records until a separate simulated confirmation, removed the disposable trial materials and verified that reuse remained blocked. A separate test started the staged JAR with inert keys and checked that no order was created. Protected approval tests used synthetic inputs. Actual provider capacity, acceptance and inbox delivery remain unverified.

Before any external trial, follow the [local guide](../../scripts/nhn_mail/PC-LAUNCHER.md) to establish independent approval, verify sender and billing conditions and authorize one consenting adult, one individual STANDARD monthly KRW 9,900 TEST purchase and two messages to one inbox. Real cleanup requires separate authorization and confirmation. Preserve uncertain outcomes without retry. B2 pilot limits, first and repeat original-download restrictions and backup arrangements remain unchanged.
