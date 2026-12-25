# Evidence Pack · WI-20261225-ATS-010

## Summary

2026-12-25 KST · qa-integ · Windows PC · Independent pre-fix review completed. Two synthetic discrepancies require WI011. External operation remains closed.

## Scope and DoD

- [x] Compare the WI008 launcher with the approved trial, NHN relay, payment gate and retained records.
- [x] Exercise ordering, quota, receipt and time boundaries without fixed ports, real inputs or network calls. Provide reproducible findings to WI011.

## Reference documents

[Handoff](WI-20261225-ATS-010-handoff.md) · qa-integ · integration review · required tiers 0 and 1 under `.claude/config/context-injection-rules.json`.

| Tier | Injected context | Use |
| --- | --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope, implementation, traceability and terminology |
| 1 | docs/policies/{security-policy,quality-gates}.md | Local checks and evidence limits |
| 2 | [Operations](../../docs/current-operations.md), [REQ](../user/REQ-20261225-ATS-003.md), [WI008](WI-20261225-ATS-008-evidence-pack.md), [runbook](../../scripts/nhn_mail/PC-LAUNCHER.md), [launcher](../../scripts/nhn_mail/pc_launcher.py), [PC contracts](../../scripts/validation/sales_pc) | Exact candidate and operator behavior |

## Evidence pointers and findings

1. **Two acceptances can point to the same provider record.** [OfflineBridge.java](../../scripts/nhn_mail/test/OfflineBridge.java) lines 23–38 returns the same request ID and sequence for both messages. [PcMail](../../scripts/nhn_mail/pc_candidate.py) lines 215–245 checks each kind separately. Launcher lines 141–147 allow both records through reconciliation. In a temporary `mail` directory use `test_pc_candidate.PcTests.setUp()`, assign its TRIAL offline bridge, create `client.trial(sql)` and `launcher.purchase` with that recipient digest. Deliver the generated verification, advance all three steps with a synthetic SQL verdict of one and HTTP 200, then deliver the generated receipt. Compare the two protected attempts and results. With the fixture order supplied to both the mocked ledger and participant and the final prompt acknowledged, call `reconcile` before and after both offline lookups. **Observed** distinct attempts and grouping keys, identical provider pairs, two ACCEPTED results, initial UNCHECKED observations, then two MATCHED lookup results. Both reconciliation calls returned normally. This demonstrates ambiguous evidence in the fixture. There was no actual provider lookup. Require distinct evidence before recording a match and make successful synthetic responses distinguishable consistently across submit and lookup.
2. **The 110-second allowance can lapse before forwarding the purchase.** [Purchase.forward](../../scripts/nhn_mail/trial.py) lines 56–71 checks [the relay](../../scripts/nhn_mail/pc_candidate.py) lines 364–370 before [edge request parsing and capabilities](../../scripts/validation/sales_pc/edge.py) lines 190–213. Use the same TRIAL test fixture with its mock bridge. Set its clock to KST 23:58:09, accept verification and advance prepare and consent. Construct an in-memory `trial.Handler` for confirm with the expected headers and a JSON body. Mock `edge.HTTPConnection`, advance the clock by five seconds in `edge._capabilities`, and stub `edge._read` to return a successful response. **Observed** one mock POST and gate index 3 with 106 seconds remaining. An immediate `relay.check_verification()` raised HOLD. This probes the forwarding boundary only. No application accepted a payment. Recheck the remaining window after connection validation immediately before the POST. Preserve any uncertain attempt and block replay.

The operator obtains the exact consent and two-message approval before provisioning. Launcher lines 231–272 reserve the original state and two units before starting SMTP. [Reservations](../../scripts/nhn_mail/package_runner.py) lines 91–125 enforce the release, month and atomic claim. [Purchase](../../scripts/nhn_mail/trial.py) lines 28–37 and 56–73 bind the used verification token and participant to each step. [Paid proof](../../scripts/validation/sales_pc/pc_mail.py) lines 58–90 and [ledger](../../scripts/validation/sales_pc/rehearse.py) lines 62–129 check the single individual STANDARD monthly KRW 9,900 TEST order and entitlement. [Receipt comparison](../../scripts/validation/sales_pc/pc_operator.py) lines 254–261 also needs participant confirmation. The launcher never initiates lookup or retries.

## Commands and tests

- `git --no-optional-locks status --short --branch` and `git rev-parse HEAD` showed main at `afb433e34ebea67ddfdf62ff10001be7868d4d8e` with unrelated working changes and an untracked launcher. `Get-FileHash scripts/nhn_mail/pc_launcher.py` returned `a9e47cef0ebeb8dd47d24ae90964efd5914b4859427cd6e716bbfcbffd717219`. `python -I -S -B scripts/nhn_mail/pc_launcher.py --fingerprint` matched WI008 at `0ad8c831f0c1d3eb97b4305481975e57607006f7da7b237c45f8d16e657068d8`.
- With `ATS_PC15_LOCAL_SYNTHETIC=0`, `python -I -S -B scripts/nhn_mail/test_pc_launcher.py -v` passed 8 and skipped 2 fixed-port integrations by design.
- `python -I -S -B -` with scripts/nhn_mail added to the import path and a unittest suite passed 13 selected checks. Select `PcTests` methods starting with `test_trial_` plus `test_worker_trial`, `test_lookup_enumeration_failure_blocks_trial`, `test_checkout_stops_before_receipt_budget_is_exhausted` and `test_malformed_acceptance`. Add `AllocationTests.test_trial_requires_both_units_on_one_release` and `test_partition_across_all_routes` from test_package_reservations. Lost replies, failed lookups, prior claims, duplicate refusal, worker timing and concurrent two-unit admission were covered. The two additional in-memory probes above exposed cases outside these passing tests.

## Risks, rollback and follow-up

Only this evidence file was added. The protected enrollment remains absent. No live allowance, price, human confirmation, external delivery or payment was verified. The [participant notice](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesPcTest.java) lines 47–51 anticipates local deletion after reconciliation. WI008 retains the stopped database even after a local match. Clarify the separate final review and approved cleanup procedure before external use. Keep all trial records and claims intact. No runtime rollback applies. WI011 owns corrections and WI012 owns independent retesting.
