# Evidence Pack — WI-20261212-ATS-041

2026-12-12 KST · se · Windows Python 3.14.3 · main 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 with shared worktree changes. [Approved scope](../user/REQ-20261212-ATS-009.md) · [Handoff](WI-20261212-ATS-041-handoff.md) · [Summary](../user/WI-20261212-ATS-041-summary.md)

## Summary and DoD

- [x] Produced a reproducible unarmed 23:00 KST worker, a separate 22:51 signer and a worker-pinned preflight. Kept historical evidence and releases unchanged.
- [x] Exercised seven synthetic dates, timing boundaries, approval exclusions, collision, missing input, history drift, key and signature errors. Confirmed no temporary fixtures remained.
- [x] Sent artifact identities and the separate policy contract to the WI042 owner. No real key, private data, deployment, mail, scheduling, provider operation, charge or Git change. Native guest evidence belongs to WI044.

## Reference documents

Handoff injection under .claude/config/context-injection-rules.json for se, local backup preparation.

| Tier | Pointers | Use |
| --- | --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope, script style, terminology and evidence |
| 1 | docs/policies/{security-policy,quality-gates}.md | Redaction and local controls |
| 2 | docs/index.md, REQ009, December 12 WI001, 020, 021, 024, 028–040 evidence | Baseline, prior reviews, rehearsal gates, native and PC timing |
| 2 | scripts/deployment/backup/{b2_native,b2_rehearsal,successor,daily_native,b2_cutover,b2_preflight,b2_pc,b2_integration}, WI036 ZIP and WI037 checker | Local implementation and immutable inputs. No frontend work. |

## Evidence pointers

The [builder](../../scripts/deployment/backup/b2_evening/package.py#L54) changes the unit renderer, schedule, authority, storage grace, witness and previous-receipt checks in memory. The otherwise unused historical daily receipt helper has no active days. The separate policy and spool ID is ats-b2e-YYYYMMDD. Worker custody is independent of signer custody. The [signer package](../../scripts/deployment/backup/b2_evening/package.py#L101) selects only required helpers and includes neither the worker nor the capture entry point. Policy ID and public key digest are part of every newly signed and replayed message. Fresh keys and external custody review are operational prerequisites, not established by the local builder.

| Pinned artifact | SHA-256 |
| --- | --- |
| WI036 b2-daily.zip | 4e77edeeb526595852f04a57c2a695a18a208262dc4769a7219adc49aced1cb4 |
| WI037 host_check.py | 37f60abf7d6ceb877441816737280d3cc36a9b627abdab355855fe720edb963d |
| b2_native/b2_witness.py | 37a3d9f1548729c6470ea42c91ed47aa62d29d6982997b9d17d1c0afdf4d052b |
| b2_evening/package.py | 9404ec1de4f7a22d70beeae0bfc620eb07ecb4c19e7ed84349965c68033fb1c7 |
| b2_evening/test_evening.py | 9f0e4939c95303148857ac70a11b16c66e3bfdc04cd7629b488537e81e1ee3d1 |
| [Worker, 385,525 bytes](../../build/WI-20261212-ATS-041/b2-daily.zip) | 4ef1e795b42f3cd3004352f4b7f3ccee143056e779c3f35e1a2cc93b55c72021 |
| Worker custody, 22 modules | 3174606eb94aa27c3b4722d8af90f95a1cfea48cb7f6f02d42fdf5e918b8dc1a |
| [Signer, 27,797 bytes](../../build/WI-20261212-ATS-041/b2-witness.zip) | 8d8dc13a4344a523ba4e9510fc93c4b71ff36b7bba2d96c2a4c31d80bb841662 |
| Signer custody, six modules | 6a89a72fe0699d049b83461391bb02f5d9c04a13b757f34dd93cf2ca6849d18c |
| [Final preflight, 10,280 bytes](../../build/WI-20261212-ATS-041/evening_host_check.py) | 5dd1d0707102417f4d81f042f2d27a8e75a9e8e07347c16afa3ccdf268ddabd3 |

The initial local host_check.py (SHA-256 f525e98fa5ed174d97917a8a9b3d9ca5466ef4cb957fd0ebdd88ac4efca37a3c) still permitted the evening window. Review caught the omission before guest use. That file remains historical only. The final checker preserves the prior 02:00–04:00 interval and adds 22:51–23:35 with 95 minutes of lead time. Both ZIPs stayed unchanged.

## Commands and tests

Follow [local reproduction](../../scripts/deployment/backup/b2_evening/README.md). Run the package command, repeat with --check, then run test_evening.py, all under python -I -S -B. The second run reproduced all three current outputs.

[Windows log](../../build/WI-20261212-ATS-041/evening-tests.log) SHA-256 b4a0a58fd397895d8ee3c204cad5e0e918c2bb3bd6cdc4a438a1bf6aefb334cf recorded **2/2** outer tests in 57.186 s, including **29/29** worker cases in 52.348 s, no failures or skips. The [integrated harness](../../scripts/deployment/backup/b2_evening/test_evening.py#L65) keeps WI036's 28 cases, updates the synthetic policy inputs and adds an evening-only test. It verifies imports from the actual extracted ZIP, the 14-plus-one start, 22 distinct final IDs, signed publication, failed first dispatch, interrupted claims, timing, authority and archive drift.

Separately, [isolated signer](../../scripts/deployment/backup/b2_evening/test_evening.py#L130) and [worker verifier](../../scripts/deployment/backup/b2_evening/test_evening.py#L186) processes used local OpenSSL and one ephemeral synthetic Ed25519 key. The signer replayed seven ledger prefixes. Worker verification passed on each date at 23:00 and 23:30. Age 2,401 seconds, wrong policy, old morning times, duplicate issuance, altered signature and ledger regression were rejected. The integrated worker cases use simulated source services, storage, clock and witness responses. They do not include this separate cryptographic exchange. The PC integration belongs to WI042.

## Limits and rollback

Withhold the three local outputs on discrepancies. Preserve all earlier packages, state, receipts, claims, backups and unresolved attempts. No production change needs reversal. Independent custody, key enrollment, protected transfer, real schedules, restore, costs, actual B1 safety backup, signer availability and delivery remain unverified here. WI041 blocks no WI in the approved plan.
