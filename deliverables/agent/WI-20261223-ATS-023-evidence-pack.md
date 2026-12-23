# Evidence Pack: WI-20261223-ATS-023

## Summary and scope

- [x] Record one dated timer, PC registration and continuity checks.
- [x] Separate scheduling from pending capture, storage reconciliation and restore.

## Reference documents

[Handoff](WI-20261223-ATS-023-handoff.md) under `.claude/config/context-injection-rules.json`, docops reporting, required tiers 0 and 1.

| Tier | Inputs | Use |
|---|---|---|
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` | Scope, verification and terminology |
| 1 | `docs/policies/{security-policy,quality-gates}.md`, `docs/architecture/system-design.md` | Redaction and assurance |
| 2 | [Entry](../../docs/index.md#current-decision-entry), [REQ031](../user/REQ-20261220-ATS-031.md), [WI121](../user/WI-20261220-ATS-121-summary.md), [WI016](WI-20261223-ATS-016-evidence-pack.md), [WI022](WI-20261223-ATS-022-evidence-pack.md) | Prior boundaries and independent review |

## Evidence pointers and commands

Docops updated [REQ002](../user/REQ-20261223-ATS-002.md), [summary](../user/WI-20261223-ATS-023-summary.md) and this pack only. The MA supplied the following observations from the actual VPS and Windows PC on 2026-12-23 at 16:50–16:56 KST. Docops performed no external operations.

| Check | Observed result |
|---|---|
| Before and after | Material, units, authorization, app, routes and listing/index checks matched the expected states. Inventory remained at 1,255 objects. Four verified and three exhausted outcomes persisted. |
| [Route](WI-20261223-ATS-021-evidence-pack.md) | `continue_route.py` check original → apply extended → check extended. Three nginx hashes unchanged. Two real HTTPS readiness checks passed including HTTP 204. |
| [Server](WI-20261223-ATS-019-evidence-pack.md) | `continue_server.py` check found no next run. Apply, verification and systemctl confirmed an active timer with only 2026-12-23 23:00 KST remaining. App, DB, nginx and socket active. No operations lock. Worker inactive pending timer. |
| [PC](WI-20261223-ATS-020-evidence-pack.md) | `continue_pc.ps1 -Action Arm` and separate `-Action Status` showed enabled, hidden, ready. First run 22:53:53 KST. Boundaries 22:53, 22:58, 23:36 and 23:45, logon from 22:51, cutoff 23:50. WAITING without ticket or claim. |

SSH ended with `PRIVATE_SESSION_CLOSED`. No failed deployment attempt was reported for this interval.

## Tests

MA reported 9 server, 8 PC and 13 route tests passed locally. Reproduce each with `python -I -S -B scripts/deployment/b2_evening_live/test_continue_<component>.py -v` for server, pc and route. WI022's overlapping tests are excluded from these counts.

## Risks, rollback and follow-up

PC sleep or network changes may interrupt signing. For authorized rollback before use, disable and verify the new PC task, restore the recognized server state before 22:50 and reverse the unused route exchange before 22:51 KST per WI019–021. Preserve prior evidence and all claims. Never replay an uncertain submission.

After 23:40 KST reconcile the signed receipt and stored objects, allowing for the last PC trigger at 23:45. Preserve unresolved outcomes. Review retention on 2027-01-22 without automatic deletion.
