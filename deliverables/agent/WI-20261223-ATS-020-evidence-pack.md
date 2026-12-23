# Evidence Pack: WI-20261223-ATS-020

## Summary

Prepared a separate, date-bound PC task for the MA-confirmed December 23 KST continuation under [REQ002](../user/REQ-20261223-ATS-002.md).

## Scope / DoD Check

- [x] One ticket date, existing enrollment, lock and 12,000,000,000-byte receipt ceiling.
- [x] Preserve immutable claims, historical monitor and exhausted days. Restrict new fault submission to one claim.
- [x] Exercise scheduling, continuity, query routing, lost reply and rollback offline.
- [ ] MA-only field verification remains outside this local WI.

## Reference Documents (Tier 0–2)

[Handoff](WI-20261223-ATS-020-handoff.md) under `.claude/config/context-injection-rules.json`, re, reliability testing, required tiers [0].

| Tier | References | Application |
| --- | --- | --- |
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` | Scope, tests, traceability and terms |
| 1 | `docs/policies/{security-policy,quality-gates}.md`, `docs/architecture/system-design.md` | Boundaries and evidence |
| 2 | [Entry](../../docs/index.md#current-decision-entry), [REQ031](../user/REQ-20261220-ATS-031.md), [WI121](../user/WI-20261220-ATS-121-summary.md), [WI016](WI-20261223-ATS-016-evidence-pack.md), [WI081](WI-20261213-ATS-081-evidence-pack.md), [field record](WI-20261213-ATS-082-field-addendum.md) | Historical results and task ownership |

## Evidence Pointers

- [PC adapter](../../scripts/deployment/b2_evening_live/continue_pc.py) lines 16–53 pin the original monitor bytes and fix the receipt query. Lines 54 onward check four verified dates and three exhausted UNKNOWN dates with matching accepted alert claims. Only the new day can issue or observe. The original monitor still owns the SHA-256 dependency pins, DPAPI, Java signing, exclusive claim and fault sender. The adapter calls the sender within the lock because the legacy child rejects the new date.
- [Scheduler](../../scripts/deployment/b2_evening_live/continue_pc.ps1) lines 20–55 create and verify a disabled hidden plan. Arm checks readiness, then stages and enables it. The original schedule cannot issue on the new date. One late check fits the same-day window because the inherited retry interval is one hour. A later trigger can recover a missing poll or an unclaimed alert.
- [Tests](../../scripts/deployment/b2_evening_live/test_continue_pc.py) use temporary synthetic journals and no live material. [Summary](../user/WI-20261223-ATS-020-summary.md) records operator timing.

## Commands & Outputs / Tests

Local Windows, December 23, 2026 KST, re. Run from the repository root.

- `python -I -S -B scripts/deployment/b2_evening_live/test_continue_pc.py -v` passed 8 of 8. Includes ticket loss, bad readiness, prior evidence loss, over-limit rejection, fixed query, date bounds and success.
- `.\scripts\deployment\b2_evening_live\continue_pc.ps1 -Action Preview` and Windows PowerShell `-NoProfile -NonInteractive -File` with the same arguments returned PREVIEW_OK. In an isolated PowerShell scope, changing the first preview trigger to December 24 caused schedule rejection. Shadowing Get-ScheduledTask, Get-ScheduledTaskInfo and Disable-ScheduledTask with local fixture functions returned DRIFT_AND_MOCK_DISABLE_OK for the new task only.
- A Python stdin fixture passed the three GETs from the PC channel to WI021's rendered handler via BytesIO with mock HTTPS, synthetic credentials and an in-memory head. With the clock 100 seconds before 22:51, challenge validation and the exact receipt query returned WI020_WI021_OFFLINE_OK 3. The authenticated query must return 204 before 23:30.
- All original local dependency pins matched. The new entry SHA-256 is `e1a7e6346b6d5597975b3223b1b642b4b8ddb4a50d701b229143e7167c47f588`. Initial text lookups using shell wildcard paths and brace expansion failed. Directory filters and explicit paths resolved them. No test failed.

## Risks / Rollback

No production, private data, actual scheduled tasks, keys or provider usage inspected. Verify the approved mail allowance separately. The local guard expects the three previously accepted alerts and permits one new claim only on a recorded fault. Sleep, source address changes, prior task lock contention and a lost journal require operator reconciliation. No proof of server capture or storage follows from task health.

Before 22:51 after WI021 is in place, the authorized MA can use the same script with `-Action Arm`, then `-Action Status`. For rollback use `-Action Disable` on the new definition and confirm disabled. This cannot retract an issued ticket. Preserve claims and server evidence. Use `python -I -S -B scripts/deployment/b2_evening_live/continue_pc.py check` for local reconciliation. Never clear or replay a claim.
