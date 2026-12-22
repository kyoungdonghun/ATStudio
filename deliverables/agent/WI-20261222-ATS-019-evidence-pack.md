# Evidence Pack · WI-20261222-ATS-019

## Summary

On 2026-12-22 KST, re reproduced PC trial and alert boundary failures, corrected the offline candidates and verified the complete synthetic checkout with two deliberately slow SMTP replies.

## Scope / DoD Check

- [x] Checked the separate TRIAL allocation, active verification, delayed checkout, duplicate suppression, PC alert history, TEST receipt and policy review draft.
- [x] Preserved the existing sales archive, browser script, reviewed artifacts, deployment, monitor enrollment and prior evidence.
- [x] Retested locally with synthetic input only. No downstream WI in the approved plan.

## Reference Documents (Tier 0–2)

[WI handoff](WI-20261222-ATS-019-handoff.md) under [approved REQ](../user/REQ-20261222-ATS-007.md). Injection rule source `.claude/config/context-injection-rules.json`, assignee re, review and testing, required tiers [0].

| Tier | Injected references | Reason |
|---|---|---|
| 0 | docs/standards/core-principles.md, development-standards.md, documentation-standards.md, glossary.md | Approval, engineering and traceability |
| 1 | docs/policies/security-policy.md, quality-gates.md | Data handling and regression |
| 2 | docs/index.md, REQ above, [design](../user/WI-20261222-ATS-003-summary.md), [trial](WI-20261222-ATS-014-evidence-pack.md), [kits](WI-20261222-ATS-015-evidence-pack.md), [policy](WI-20261222-ATS-016-evidence-pack.md) | Prior accepted behavior and limits |
| Files | scripts/nhn_mail/package.md, trial.py, PC.md, VPS.md | Execution paths and reconciliation |

## Evidence pointers

- [trial.py](../../scripts/nhn_mail/trial.py#L27) lines 27–75 and 128–171 use WI018 Reservations for the full two-unit share before opening the listener. The isolated journal uses the sample plan for the fixture month. The edge refuses queued purchase steps, checks the sole used token against a digest of the exact accepted verification link and checks eligibility again after SQL. A mismatched digest is also rejected in MySQL after checkout.
- [pc_candidate.py](../../scripts/nhn_mail/pc_candidate.py#L137) lines 137–186 and 265–391 check time remaining again before handing off to the worker, require consistent PC claims and stop on unavailable lookup history. A new PC alert may reserve via WI018 before claiming. The pre-reserved caller remains supported. A claimed receipt cannot repeat its proof query or submission. The token digest is kept in process memory.
- [Capture and slow_browser](../../scripts/nhn_mail/trial.py#L83) delay each successful SMTP reply to at least 13 seconds. The fixture checks the WI141 browser script SHA-256 before making an isolated copy. It extends only the registration and payment waits to 115 seconds. The original 12-second waits resume thereafter. The 180-second child watchdog remains in force.
- [PC tests](../../scripts/nhn_mail/test_pc_candidate.py) and [purchase tests](../../scripts/nhn_mail/trial_test.py) cover the cases below. WI018 pins pc_candidate.py at SHA-256 `72e1a7db35af3ff8af9d8697070bdf4dce8345d3c3002b906942f2ab2d0854d4`.

## Commands and results

Windows, main `207627434fa350a8908f9d4eb02d1115a9ce9496` plus existing working changes. Use the reviewed WI010 distribution, existing sales JAR, MySQL 8, JDK 17, Node and Chrome from the local environment. From the repository root in PowerShell run

    Push-Location scripts/nhn_mail
    python -B -m unittest -q test_pc_candidate
    python -B -m unittest -q trial_test
    Pop-Location
    python -B scripts/deployment/b2_policy/test_nhn_review.py
    $env:PLAYWRIGHT_MODULE=Join-Path $env:LOCALAPPDATA 'npm-cache/_npx/e41f203b7505f1fb/node_modules/playwright-core'
    python -I -B scripts/nhn_mail/trial.py

## Tests

| Earlier observation | Corrected behavior |
|---|---|
| A legacy claim pair with NHN records was reported as ACCEPTED. A simulated directory read failure made lookup history appear empty. | Mixed claims yield UNCONFIRMED. A lookup enumeration failure blocks checkout. Neither case resubmits. |
| A worker could start with 20 seconds remaining before KST midnight or the PC 24-hour deadline. An order could start with only 110 seconds remaining. | The full worker or browser window must fit strictly before the deadline. An already approved receipt can still proceed if the worker fits. |
| A 30-second simulated paid-order query still reached the 20-second worker under a 45-second SMTP client. | The trial refuses handoff at 20 elapsed seconds, leaving five seconds of reply margin. The claim remains consumed and the second request does not repeat SQL. |
| Verification counted used tokens without binding the accepted link. Eligibility could expire during SQL. Concurrent consent waited behind preparation in the two-second contention test. | Exact token and fresh eligibility are required. The concurrent request is refused immediately. A failed or interrupted step stays held. |
| The trial supplied a constant two units. | Insufficient share, prior use, wrong month and journal replay are refused. Two available units reserve together. |

Unit runs passed 33 PC tests, 10 trial tests and 3 independent WI016 draft tests. The normal-speed browser completed once. Introducing the 13-second SMTP delay reproduced the 12-second browser failure at register with `Browser did not reach verify`. Listener counts were zero on 19125, 19412 and 19413 after failure. After the focused browser-copy test passed, a fresh disposable integration completed with both delays. The browser, ledger and Java markers agreed on one verified participant, three guarded steps, one simulated billing issue, one KRW 9,900 monthly STANDARD charge and two offline acceptances. Callback replay added no charge. The wrong verification digest matched zero rows. All three ports closed. Sales JAR SHA-256 remained `b35f382bb6c80d701e4d940a58000717f529a48ce1a533fae5f401437ddcbdaa`.

## Risks / rollback

- The reviewed [PC app](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesPcTest.java#L185) configures the 45-second SMTP read. The [SQL helper](../../scripts/sales_migration/rehearse.py#L58) allows 30 seconds. The [edge](../../scripts/validation/sales_pc/edge.py#L205) allows 100 seconds per backend socket operation. The [PC Axios client](../../frontend/src/api/client.ts#L35) sets 110 seconds, also present as `timeout:11e4` in the pinned bundle. These limits cannot guarantee completion under scheduler stalls, service delay or connection loss. The 13-second checks exercise the synthetic path only.
- The [WI016 notice](../user/WI-20261222-ATS-016-summary.md) matches the designated adult, two notices and one TEST purchase. The existing PC signup text does not name the new processor. The proposed disclosure remains a separate review draft. No publication, contract or participant consent was verified.
- The local check covers this loopback edge. Each fixture has a new sample budget. Copies, stale restores, external spend, live providers, actual inbox delivery, real billing, deployment and monitoring schedules remain outside this evidence.
- To withdraw, keep this offline entry disabled and retire the matching review kit. Preserve historical records, budget holds and prior binaries. Never replay a payment or message to reconcile uncertainty. [User summary](../user/WI-20261222-ATS-019-summary.md).
