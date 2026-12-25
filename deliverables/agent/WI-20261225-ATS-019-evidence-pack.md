# Evidence Pack · WI-20261225-ATS-019

## Summary

2026-12-25 KST, Windows, Python 3.14.3. The MA ran the final synthetic tests. The re reviewer independently checked the working files, aggregate fingerprint and contracts across WI016–018. **118 distinct tests passed and one historical integration test was skipped. External entry remains closed.**

## Scope / DoD check

- [x] Reconcile the approved ledger, two-unit TRIAL claim, consumed state, protected comparison and separate disposition across the three final modules.
- [x] Preserve one designated consenting adult, one individual STANDARD monthly KRW 9,900 TEST purchase and two messages to one inbox.
- [x] Run the serialized Chrome and standalone JAR tests on loopback, check the final fingerprint and account for overlapping runs once.
- [x] Use disposable synthetic data only. Preserve B2 pilot limits, both original-download blocks, backups, historical approvals and the closed external entry.

## Reference documents

The [WI019 handoff](WI-20261225-ATS-019-handoff.md) supplies the re role for [REQ005](../user/REQ-20261225-ATS-005.md). The required tier for re under `.claude/config/context-injection-rules.json` is 0. The handoff adds the following policy and task context for the final review.

| Tier | Injected references | Use |
| --- | --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope, code contracts and evidence |
| 1 | docs/policies/{security-policy,quality-gates}.md | Private inputs and bounded tests |
| 2 | docs/current-operations.md, [REQ004](../user/REQ-20261225-ATS-004.md), [WI015](WI-20261225-ATS-015-evidence-pack.md) | Pilot restrictions and previous integration |
| 2 | scripts/nhn_mail/{pc_approval.py,pc_disposition.py,PC-LAUNCHER.md,pc_launcher.py}, scripts/validation/sales_pc | Claim, gateway, reconciliation and disposition |

## Evidence pointers

WI019 updates the [local guide](../../scripts/nhn_mail/PC-LAUNCHER.md), this evidence pack and the [consolidated summary](../user/WI-20261225-ATS-019-summary.md). The code remained frozen during this review.

| Earlier reproduction and correction | Final interface checked by re |
| --- | --- |
| [WI016](WI-20261225-ATS-016-evidence-pack.md) reproduced expiry during review and an incompatible ledger passing provisioning. | [pc_approval.py](../../scripts/nhn_mail/pc_approval.py) lines 43–155 check the monthly plan, date, schema, original file identity and usage. The enrollment carries the ledger identity. After consumption the same two-unit event and marker must remain. |
| [WI018](WI-20261225-ATS-018-evidence-pack.md) reproduced missing mail revalidation and late forwarding. | [pc_launcher.py](../../scripts/nhn_mail/pc_launcher.py) lines 159–212, 254–279 and 362–423 check the approved book before reservation, recheck the consumed approval at the gateway, both mail submissions and shutdown, and pass that book and the compared rows to record_match. The gateway includes admission time in the 110-second budget. |
| [WI017](WI-20261225-ATS-017-evidence-pack.md) reproduced disposal despite missing or changed quota evidence. | [pc_disposition.py](../../scripts/nhn_mail/pc_disposition.py) lines 43–152 use verify_claim and bind the original allocation, identity and consumed digest into the v2 seal. Separate confirmation checks the sealed evidence under lock. A later review uses the original month without taking a new reservation. |

## Commands and outputs

- `git status --short --branch` and `git rev-parse HEAD` showed main at `afb433e34ebea67ddfdf62ff10001be7868d4d8e` with local changes including untracked candidate files. The tested working set extends beyond that commit.
- The MA obtained the same SHA-256 before and after the serialized run with `python -I -S -B scripts/nhn_mail/pc_launcher.py --fingerprint`. The re reviewer independently obtained `eeed14aa9595ff7a6bf3c52f6b54054ffe309091d780de1448c55ebb648e6a63`, exit 0. The previous WI015 digest identifies earlier bytes only.
- The re reviewer used `Get-FileHash -Algorithm SHA256` on the six module and test files below. All matched WI016–018. The separate WI008 staged sales JAR matched `54bb69d5a4046e73866f8fef63b98394c7851bdae4ce39eedef0011ab78cf14b`. The aggregate includes test_pc_launcher.py. The two other unit test files are measured separately.
- After checking that trusted_digest still returns None, the MA observed `PC15 NHN HOLD`, exit 2, for `python -I -S -B scripts/nhn_mail/pc_launcher.py --run`. This observation applies only to this disabled version. Never use that command to probe an enabled launcher.

| File under scripts/nhn_mail | SHA-256 |
| --- | --- |
| pc_approval.py | 5255234e4f044a5fd461bf10bf52bce6d145fe3259ba76ae6280a3f1a716c466 |
| test_pc_approval.py | 7b0881b90661f19b5c3976364da53fa31b2bbfcac080e330aa76a16f7284f4b9 |
| pc_disposition.py | 5129a0b765e1c8b63437691083671ea8df798e957a7fea79079bb92c01c33ab2 |
| test_pc_disposition.py | 9e46ce40cdb1fd2b100267cd3a4d3709da376142ac3da074eea4fde198250e8e |
| pc_launcher.py | 3d8734e13d68188e98c7e29fd1271b8f295a50414625716851525545a950cbf5 |
| test_pc_launcher.py | e80fa630545c8943c831d288e0813380ade4d83b9b78b217184fd558c6d5c1e0 |

## Tests

MA results from the repository root unless otherwise indicated. Keep `ATS_PC15_LOCAL_SYNTHETIC=0` for related regressions. Use the [guide's opt-in settings](../../scripts/nhn_mail/PC-LAUNCHER.md#local-checks) only for the launcher suite, with exclusive access to ports 19125, 19412 and 19413.

| Command | Passed | Skipped | Seconds |
| --- | ---: | ---: | ---: |
| `python -I -S -B scripts/nhn_mail/test_pc_approval.py -v` | 10 | 0 | 31.437 |
| `python -I -S -B scripts/nhn_mail/test_pc_disposition.py -v` | 17 | 0 | 5.099 |
| `python -I -S -B scripts/nhn_mail/test_pc_launcher.py -v` with opt-in | 21 | 0 | 137.553 |
| In scripts/nhn_mail, `python -B -m unittest test_trial_faults test_package_reservations test_pc_candidate` | 46 | 0 | 8.377 |
| `python -B -m unittest scripts.validation.sales_pc.test_edge scripts.validation.sales_pc.test_pc_mail scripts.validation.sales_pc.test_pc_operator` | 24 | 1 | 2.284 |
| **Distinct cases** | **118** | **1** | |

The only skip was the historical `test_pc_operator.RetainedTrialTest.test_retained_mysql_and_browser` opt-in case. The final 21 launcher cases include WI018's 19 unit cases and both current integration cases. Earlier focused runs, timing probes and prior WI totals add no cases here.

- [Launcher tests](../../scripts/nhn_mail/test_pc_launcher.py) lines 36–190 check the closed entry and exercise synthetic protected enrollment, merchant changes, another ledger, delayed SMTP and post-shutdown drift. They intercept the session or substitute provider operations. Selected owner checks are mocked. WI016 covers a real Windows ACL lifecycle.
- Lines 516–584 use candidate classes through SalesPcRehearsal, Chrome, disposable MySQL, synthetic Toss, a real temporary SQLite ledger and inert DPAPI copies. One simulated issuance, charge and receipt marker each accompanied ordered offline exchanges `POST 1` and `POST 10`. The test observed retained state before separate simulated confirmation and verified local removal, surviving completion evidence and replay refusal. It supplied a synthetic enrollment directly.
- Lines 487–513 start the standalone staged JAR with inert keys. Capabilities passed. Orders, agreements, tokens and notices stayed empty. The MA found zero listeners on the three loopback ports after the suite using `Get-NetTCPConnection -State Listen -ErrorAction Stop` filtered to those ports.

## Risks / rollback

No real enrollment, credentials, provider usage, message, inbox receipt, Toss transaction, actual disposal, production access, new cost, backup change or Git write occurred. The review cannot establish provider capacity, runtime latency or recovery from a full environment rollback. An interruption can leave partial removal. Preserve remaining records and reconcile without retry, including after a lost response or a change of day.

Keep external entry closed. If withdrawing the candidate, retire WI016–018 together and withdraw the corresponding guide instructions. Preserve history, prior approvals, original ledgers, seals and all consumed or uncertain state. Do not downgrade seals or clear reservations. WI019 blocks no successor in REQ005. Real enrollment, external execution and disposition require separate authorization.
