# Evidence Pack: WI-20261223-ATS-016

## Summary

Docops reconciled the MA's December 23 B2 observations with the local sales rehearsals and outstanding decisions for ⑭–⑰.

## Scope / DoD Check

- [x] Separate PC polling, VPS execution, stored bytes and recovery readiness.
- [x] Record failure dates and distinguish live observations from local tests.
- [x] Preserve existing restrictions, decisions and original roadmap numbering.

## Reference Documents (Tier 0–2)

Injected pointers from [handoff](WI-20261223-ATS-016-handoff.md) under `.claude/config/context-injection-rules.json`, docops, documentation, required tier 0.

| Tier | Pointers | Use |
| --- | --- | --- |
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` | Scope, evidence, language and terminology |
| 1 | `docs/policies/{security-policy,quality-gates}.md`, `docs/architecture/system-design.md` | Redaction and verification boundaries |
| 2 | [Decision entry](../../docs/index.md#current-decision-entry), [scope](../user/REQ-20261223-ATS-001.md), [roadmap](../user/REQ-20261220-ATS-031.md), [prior checkpoint](../user/WI-20261220-ATS-121-summary.md), [NHN](../user/WI-20261222-ATS-024-summary.md) | Dates, prerequisites and outstanding work |

## Evidence Pointers

Only [the summary](../user/WI-20261223-ATS-016-summary.md) and this pack belong to this documentation change. Local checkout at review was dirty on main at `93a907c9adf8717fa0069bf7ed4865b1f6ad8fbf`. HEAD alone cannot identify the operating binary or a rebuilt candidate.

### Commands & Outputs — MA operator, 2026-12-23 15:14–15:18 KST

The operator supplied these aggregate observations from the PC, host-pinned SSH session and object store. Docops did not repeat remote checks. The session ended and temporary scratch under `/run` was removed.

- `systemctl show atstudio-b2-evening.timer` returned active, last trigger December 19 at 23:00 KST and empty NextElapseUSecRealtime. The service exited 0 at 23:00:22. atstudio, atstudio-b2-db and nginx were active. `df --output=avail -B1 /` reported 69,358,419,968 available bytes.
- The first PC invocation without `-S` returned HOLD MODE. `python -I -S -B scripts/deployment/b2_evening_live/pc_monitor.py check` produced the signed results below. The scheduled task was Ready with a future poll, last run 15:09 exit 0 and legacy task disabled.
- Installed `server_worker.py` SHA-256 was `EB98C24C2A219A2EC557FF2027888087F217C2B9E9E0DE2925C0237F14815EF2`. The operator checked configured routes with `storelib.native`, read-only rows, baseline and `listing_sha`. The listing matched December 19, including 15 unchanged B1 points, one initial B2 snapshot and four daily sets. The operator read `verified.json` and checked the daily bytes using SHA-256.

| December KST | PC | VPS receipt and recorded size in bytes | Daily objects |
| --- | --- | --- | --- |
| 13 | VERIFIED | OK 1,205,203 | 7 matched |
| 14 | VERIFIED | OK 1,661,419 | 7 matched |
| 15 | VERIFIED | OK 1,661,262 | 7 matched |
| 16–18 | UNKNOWN, alert accepted, eight tries without ticket | FAIL 0 each | 0 |
| 19 | VERIFIED | OK 1,659,434 | 7 matched |
| 20–23 | No further selected dates | No receipts | 0 |

Each success had matching done and receipt points. Alert acceptance does not prove human receipt. No failed date was reclassified. Hash checks covered 28 daily objects. The B1 and initial snapshot comparison covered inventory only.

`ledger_cfg` returned EMPTY. The exclusion ledger digest matched December 19. The stability check found no unfinished storage or media jobs and `lslocks` showed no operations lock. `media_tree` resolved 422/422 database paths across 211 tracks with 423 files including a marker. No later media metadata changes appeared. Selected creation/update counts since December 20 00:00 were zero for users, tracks, payment_orders and storage_mutations. Other tables, deletions and full database equality remain unproven.

## Tests and follow-ups

Local evidence can be checked against the December 23 WI summaries in `deliverables/user/` and their matching packs in `deliverables/agent/`.

- ⑭ [001](WI-20261223-ATS-001-evidence-pack.md), [002](WI-20261223-ATS-002-evidence-pack.md), [006](WI-20261223-ATS-006-evidence-pack.md), [007](WI-20261223-ATS-007-evidence-pack.md), [012](WI-20261223-ATS-012-evidence-pack.md) cover route review, declaration and UI changes. The pricing list includes 132/171 operations. Pilot consent and direct withdrawal account for the two exclusions beyond the 37 held operations.
- ⑮ [010](WI-20261223-ATS-010-evidence-pack.md) covers simulated PC checkout. [013](WI-20261223-ATS-013-evidence-pack.md) reproduces a historical archive only. The separate December 22 NHN kit review skipped ten sales checks. No provider result follows from these runs.
- ⑯ [003](WI-20261223-ATS-003-evidence-pack.md), [004](WI-20261223-ATS-004-evidence-pack.md), [008](WI-20261223-ATS-008-evidence-pack.md), [009](WI-20261223-ATS-009-evidence-pack.md) cover preparation, isolated restore, alerts and 112 GETs across two boots of the archived pricing JAR. [015](WI-20261223-ATS-015-evidence-pack.md) passed 48 monitor and 10 read tests after corrections. Losing the entire journal defeats the replay guarantee. Check [014](WI-20261223-ATS-014-handoff.md) separately for candidate execution, pending at this review.
- ⑰ [005](WI-20261223-ATS-005-evidence-pack.md) and [011](WI-20261223-ATS-011-evidence-pack.md) cover synthetic closure, projection and recovery. Independent checks rejected 35 invalid fixtures and detected eight damaged copies. A withheld receipt after commit requires reconciliation before another action.

Docops used `git branch --show-current`, `git rev-parse HEAD`, `git status --short` and local text comparison. Validate relative Markdown targets with PowerShell `Test-Path` from each report's directory. No application suite or remote operation was repeated for this report.

## Risks / Rollback

No future backup was established. Confirm coverage dates and costs before renewal. Keep public enrollment, original delivery, external TEST execution, migration and ⑱ outside this checkpoint. See the summary for client decisions. To roll back this report, withdraw only the two WI016 reports, preserving the handoff and historical evidence. No runtime rollback applies.
