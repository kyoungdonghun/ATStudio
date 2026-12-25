# Evidence Pack for WI-20261225-ATS-018

## Summary

2026-12-25 KST, qa-integ, Windows PC, Python 3.14.3. Bound the PC15 session to its approved ledger, checked the remaining request time and revalidated the consumed approval before mail submission and after database shutdown. External entry remains closed.

## Scope and DoD

- [x] Preserve one designated adult, one individual STANDARD monthly KRW 9,900 TEST purchase and two messages. The trust source still returns None.
- [x] Keep the original reservation, separate disposition and no-retry behavior. Refuse changed approval records and late writes.
- [x] Use temporary synthetic records and unit tests only. WI019 owns the exclusive fixed-port checks.

## Reference documents

The [handoff](WI-20261225-ATS-018-handoff.md) applies the qa-integ role under [REQ005](../user/REQ-20261225-ATS-005.md) and `.claude/config/context-injection-rules.json`.

| Tier | Context | Use |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope and reproducible evidence |
| 1 | docs/policies/{security-policy,quality-gates}.md | Private inputs and safe checks |
| 2 | docs/current-operations.md, [REQ004](../user/REQ-20261225-ATS-004.md), [WI015](WI-20261225-ATS-015-evidence-pack.md), scripts/nhn_mail/{PC-LAUNCHER.md,pc_approval.py,pc_disposition.py,pc_launcher.py}, scripts/validation/sales_pc | Original lifecycle, authority and retention |

## Evidence pointers

1. On the previous launcher, two synthetic MIME deliveries through the session's plain PcMail relay with a mocked TRIAL bridge made two submit calls and zero calls to current_review. A simulated twelve-second approval check still forwarded one signup with a 100-second upstream timeout. To reproduce on the previous bytes, use the test_pc_candidate.PcTests mock bridge in TRIAL mode with its verification and receipt messages. Separately call the guarded signup handler with a mock connection and advance a mocked monotonic clock in CheckoutWindow.current. No sockets are needed.
2. [pc_launcher.py](../../scripts/nhn_mail/pc_launcher.py) lines 159–213 serialize revalidation with admission. The clock starts at gateway dispatch, before the billing SQL check, body consumption and socket capability request. Signup and billing must leave room for the actual upstream timeout within the PC client's 110 seconds. See [client.ts](../../frontend/src/api/client.ts) and [edge.py](../../scripts/validation/sales_pc/edge.py). The original 30-minute and KST limits still apply. The check cannot measure time before dispatch or guarantee a complete browser response.
3. The mail subclass revalidates the approval after the relay records each claim, including the receipt after billing. It keeps the original SMTP start deadline from [pc_candidate.py](../../scripts/nhn_mail/pc_candidate.py). The 45-second reply allowance includes 20 seconds to begin, a 20-second worker and five seconds of margin. The participant's return prevents new gateway writes. An already admitted action can finish under its existing approval and deadline.
4. Launcher lines 254–318 and 362–423 bind the actual ledger path and file identity supplied by WI016, recheck KST day before each claim and require consumed status and marker after reservation. Startup, gateway admission, mail submission and post-shutdown matching all recheck the enrollment. The original book reaches WI017 under the lock. A mismatch before matching leaves the claim in place. A later, separately confirmed disposition remains independent of the original approval day.
5. [test_pc_launcher.py](../../scripts/nhn_mail/test_pc_launcher.py) lines 89–190 cover another ledger, missing consumption, changed merchant pins at SMTP and shutdown, expiry and two permitted mock submissions. Lines 292–318 check midnight during local admission. Lines 351–444 cover the active and delayed gateway. Lines 516–539 give the opt-in Chrome fixture its own correctly named ledger and identity under the disposable private root.

## Commands and outputs

- `git status --short --branch` and `git rev-parse HEAD` showed main at `afb433e34ebea67ddfdf62ff10001be7868d4d8e` with existing changes. The two launcher files are untracked. No Git writes.
- `Get-FileHash scripts/nhn_mail/pc_launcher.py,scripts/nhn_mail/test_pc_launcher.py` produced SHA-256 `3d8734e13d68188e98c7e29fd1271b8f295a50414625716851525545a950cbf5` and `e80fa630545c8943c831d288e0813380ade4d83b9b78b217184fd558c6d5c1e0` respectively.
- `python -I -S -B scripts/nhn_mail/pc_launcher.py --fingerprint` measured `eeed14aa9595ff7a6bf3c52f6b54054ffe309091d780de1448c55ebb648e6a63` during WI018. WI019 independently measures the final set. No approval was issued.

## Tests

- Five focused launcher tests passed in 0.622 s. They covered the protected fixture at shutdown and SMTP, final gateway timing, signup admission and application startup.
- With `$env:ATS_PC15_LOCAL_SYNTHETIC='0'`, `python -I -S -B scripts/nhn_mail/test_pc_launcher.py -v` ran 21 tests in 2.958 s, exit 0. Nineteen passed. Chrome and standalone JAR checks were deliberately skipped. Protected fixture unit tests substitute the owner check.
- Separate one-sample timing before the final midnight test was added used real Windows owner checks, CurrentUser DPAPI and aggregate measurement on temporary synthetic data. In isolated Python, point private_root at a temporary directory, reserve its private child, redirect private_root to that child and use test_pc_approval.fixture. Block the network command and substitute only the fixture's trust digest. Provision once, reserve the nested run state and take two units under the lock. Measure a guarded signup with current_review(claimed=True) and a mock connection with timeout 100. Close the window and measure the same review again. The mock received one call after 4.288 s and the same-day review after closure completed in 4.100 s. These samples exclude real HTTP, SQL, billing and provider requests. They do not predict worst-case latency.

## Risks and rollback

Slow local checks or a day change can leave a consumed run held for review, including after an operator delay. Preserve all evidence and reconcile without retry. To withdraw this candidate, keep trust disabled and retire only the coordinated WI016–018 candidate changes. Keep prior approvals, reservations, backups and historical evidence. No private enrollment, provider, inbox, real transaction, production operation or real disposal was exercised.

## Follow-up

WI019 owns the final fingerprint, serialized loopback integration and consolidated summary.
