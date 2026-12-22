# Evidence Pack · WI-20261222-ATS-017

## Summary

On 2026-12-22 KST, qa-integ reproduced a late SMTP acknowledgement and a stale reservation day. The offline VPS candidate now preserves the backup identity, passes the reviewed timeout to the producer's client and rechecks the claim before dispatch. [User summary](../user/WI-20261222-ATS-017-summary.md)

## Scope / DoD Check

- [x] Trace the original alert, SMTP relay, worker and claim lifetimes through the candidate.
- [x] Reproduce boundary failures, correct the local candidate and test refusal, loss, concurrent replay and recovery.
- [x] Supply the WI018 integration contract and hashes. Keep the original producer, existing packages, schedules and deployment unchanged.

## Reference Documents (Tier 0–2)

[Handoff](WI-20261222-ATS-017-handoff.md) and [approved scope](../user/REQ-20261222-ATS-007.md). MA supplied the pointers for qa-integ under `.claude/config/context-injection-rules.json`. Tiers 0 and 1 are required for this integration review.

| Tier | Input | Purpose |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope, evidence and terminology |
| 1 | docs/policies/{security-policy,quality-gates}.md | Synthetic test restrictions and rollback |
| 2 | docs/index.md, REQ above, deliverables/user/WI-20261222-ATS-003-summary.md, deliverables/agent/WI-20261222-ATS-{014,015,016}-evidence-pack.md | Route ownership, historical tests and packaging |
| Task | scripts/nhn_mail/{package.md,trial.py,PC.md,VPS.md} | Producer and route boundaries |

## Evidence Pointers

- [Producer](../../scripts/deployment/backup/alert_delivery.py#L87) reserves the event first. The window, sorted distinct codes, endpoint, sender, recipient and optional test ID determine the event. [Monitor](../../scripts/deployment/backup/status_transfer.py#L278) passes the caller's SMTP factory to this producer. The legacy helper requests 20 seconds even when the application overlay is 45000 ms. The [operator probe](../../deploy/single-vps/operator-mail/operator_mail.py#L58) uses 50 seconds independently. The application [default](../../src/main/resources/application.yml#L37) is 10 seconds. Actual deployed overrides were outside this review.
- [New adapter](../../scripts/nhn_mail/vps_backup.py#L32) supplies `backup_smtp_factory(client, timeout_ms=45000)` for that injection point. It requires the original local 19125 endpoint and the expected 20-second input. The fixture uses real smtplib login and serialization with two bounded in-memory queues and the real [SMTP handler](../../scripts/nhn_mail/vps_smtp.py#L105). Its 12-second idle read applies to client commands. A private temporary exclusive file simulates the POSIX claim and preserves its name. No listener starts.
- [Relay](../../scripts/nhn_mail/vps.py#L260) starts a 10-second monotonic admission budget at DATA completion. SQLite busy waits are 2 seconds per wait. After the reservation commits, the relay rechecks its binding, KST day and remaining time. It passes the same day and absolute deadline to WI018 Metered.submit_claim. A definite pre-worker deadline or date refusal consumes the claim. A missing response remains unknown. A prior accepted fingerprint still receives an acknowledgement without another submission.
- [Bridge](../../scripts/nhn_mail/nhn_bridge.py) applies a 20-second worker deadline that includes preparation. The [Java client](../../scripts/nhn_mail/NhnClient.java#L51) sets a 10-second request timeout and a 4-second connect timeout. These are nested limits. A 45-second producer read leaves a nominal 15 seconds for result persistence, acknowledgement and overhead after admission and worker budgets. Filesystem stalls, suspension and network scheduling can exceed this allowance.
- [New regressions](../../scripts/nhn_mail/test_vps_backup.py) include a real offline WI010 worker exchange, synthetic clock delays, injected factory restriction, producer identity, duplicate and admission checks.

## Commands & Outputs / Tests

Windows, Python 3.14.3, local main `207627434fa350a8908f9d4eb02d1115a9ce9496` plus the working tree, from repository root.

1. Before editing, wrapped `test_vps.Tests().open().reserve` to advance the fixture clock by ten seconds after the original call. The old relay recorded 2026-12-31 accepted with one submission at 2027-01-01 KST. The corresponding new regression records refused with no submission.
2. `python -B -m unittest discover -s scripts/nhn_mail -p "test_vps*.py" -v` passed 45/45 in 29.691 seconds. The unchanged legacy producer timed out after an injected 21-second acknowledgement even though the relay committed. The new adapter accepted the same delay. At 45 seconds it held the consumed claim. Eight concurrent requests produced one submission and seven holds. The 21- and 45-second values are clock simulations.
3. `python -B -m unittest discover -s scripts/deployment/backup -p "test_alert_delivery.py" -v` passed 11/11 in 0.191 seconds.
4. In scripts/nhn_mail, `python -B -m unittest test_nhn_bridge.BridgeTests.test_pipe_limits test_nhn_bridge.BridgeTests.test_lost -v` passed 2/2 in 3.062 seconds. The pipe case includes a local sleeping child and a 0.3-second deadline.

| Candidate file under scripts/nhn_mail | SHA-256 |
|---|---|
| vps.py | d6694bd0661f12c0c9aaa3c7f25884f643409b647d4ed8d68e01be4a71c67d7d |
| vps_backup.py | 9a079aa45c74130e617c69ff8967b9fdce1ae8e6467220fce60f8df096846761 |
| test_vps_backup.py | 00ef1de7928e0758343fd32cd1250c23fef3a51e81f29ba33245ad96f131d228 |

## Risks / Rollback

WI018 owns package pins, metering, final clock checks after quota and the archive test. A plain Relay without Metered is a component fixture. Production still requires a separately reviewed launcher to supply the protected ledger, metered bridge and timing adapter. No native POSIX custody, real socket timing, provider call, inbox delivery, billing, activation or live changes were exercised. To withdraw, keep outbound disabled, retain both claim layers and reconcile unknown outcomes before replacing any component. The WI015 archive retains the previous candidate. No dependent WI in the handoff.
