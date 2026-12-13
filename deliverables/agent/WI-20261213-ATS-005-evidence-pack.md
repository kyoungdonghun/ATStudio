# Evidence Pack — WI-20261213-ATS-005

2026-12-13 KST · cr · Windows Python 3.14.3 · main 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 with shared working-tree changes.

## Summary

Bound the local PC monitor to the full approved policy and checked observation and alert times before acting.

## Scope and DoD

- [x] Reproduced policy confusion, stale alert authority and future observation acceptance with synthetic inputs.
- [x] Passed positive, missing, signed failure, conflict, uncertain reply and clock checks. Preserved prior sources, packages and claims.
- [x] Local fixtures only. No remote call, real sender, installation, charge, production change or Git write.

## Reference documents

[Handoff](WI-20261213-ATS-005-handoff.md) under `.claude/config/context-injection-rules.json` for cr, review and integration testing, required tier 0.

| Tier | Injected pointers |
|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md |
| 1 | docs/policies/{security-policy,quality-gates}.md |
| 2 | docs/index.md, [REQ002](../user/REQ-20261213-ATS-002.md), [WI003](WI-20261213-ATS-003-evidence-pack.md), WI001–002, b2_link. December 12 WI001, 020, 021, 024, 028–049 and package pointers in the handoff including [WI046](WI-20261212-ATS-046-evidence-pack.md). Evidence pack standard, access control policy and eval report template. |

## Evidence pointers

SHA-256 under scripts/deployment/backup/b2_link. The first three files changed in this WI. The last two are peer inputs.

| File | Digest |
|---|---|
| pc_runner.py | 01f8eaa5342f0806d2cb3ba5a74bcede0b373d79f503b32812d0e1e8042a0d16 |
| test_pc_runner.py | d98234d3415c7a693de11e40fec2650381e46aa89d1b1cd921b7972f02131b27 |
| README.md | 43098c3021177b7c58cf978ca2774cef9116b507890fbf5e010b75b4b598bc42 |
| secure_link.py | e678c2c681f9f91c15e490f2c1b8e424f4d3f362a3040cdc8fe7c329b31d44a4 |
| signer_bridge.py | 060cde556ad349e729931c9c5ffd49f112d76d8d1b698f8b8919f6690b272d3d |

[Runner](../../scripts/deployment/backup/b2_link/pc_runner.py) lines 137–200 wrap the pinned WI046 monitor tag and review the journal against the runner clock. An alert route samples both clocks at authorization and before submission. A mismatch in KST date or a runner clock reversal holds the submission. The claim remains consumed. Polling remains independent of the handoff channel. The WI046 ZIP digest is 2253473e9fbfc42e5c489957ab6950a1e3e8a4e3ccdd882779fed68c29f3e734. The WI048 fixture checks ZIP members, source dependencies and OpenSSL before the synthetic workflow.

## Commands and tests

Use `python -I -B -S scripts/deployment/backup/b2_link/test_pc_runner.py -v` from the repository root. Append the filters below for targeted runs. Logs and the original three source files are under [local outputs](../../build/WI-20261213-ATS-005/).

| Run | Outcome |
|---|---|
| [Before](../../build/WI-20261213-ATS-005/before.log) with `-k test_future -k test_same_day -k test_route` | Three tests failed, four failed assertions. A synthetic failed receipt was accepted with a different repository pin or a clock earlier than its observation. November approval reached a mock callback in December. The changed link digest blocked the delivery path independently. |
| [WI004 pin only](../../build/WI-20261213-ATS-005/pin-only.log) with `-k test_future` | One failed test. The same future record allowed the mocked handoff call. |
| [Focused](../../build/WI-20261213-ATS-005/focused.log) with the first filters and `-k test_uncertain` | 4/4 passed after correcting the three paths. |
| [Final](../../build/WI-20261213-ATS-005/full.log) without filters | 13/13 passed in 28.042 s, zero failures or skips. Log SHA-256 746b841d4c481cabffd4f0c9be13454e72ff1396293b03d0968bccb51f72184e. |

The full run includes a mock accepted claim, a clock reversal during authorization, eight missing checks, lost deposit acknowledgment and seven simulated dates through loopback mTLS and memory HTTPS. [Separate legacy check](../../build/WI-20261213-ATS-005/legacy.log) created an empty WI046 Monitor with initialize=True in a disposable fixture. Runner.poll at START raised B2E_POLL_HOLD. The original SQLite SHA-256 was identical before and after.

## Risks and rollback

The new local tag depends on WI046 private hooks. Revalidate on any package change. Existing WI003 tags cannot be migrated implicitly. Preserve old journals, holds and original files. Withhold the caller on mismatch and use the retained pre-review sources only for isolated comparison. No installed state requires rollback. External continuity, clock correctness, credentials, ACLs, actual alert delivery, backup and restoration remain unverified. No dependent WI in this handoff.
