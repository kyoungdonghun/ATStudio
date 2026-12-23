# Evidence Pack · WI-20261223-ATS-022

## Summary

CR found no blocking integration defect in the one-date B2 continuation for December 23, 2026 KST. This independent review covers local Windows files and synthetic wire tests only.

## Scope / DoD check

- [x] Match the timer, signer, receipt query and date limits.
- [x] Trace historical evidence, duplicate prevention, failures and recovery.
- [x] Keep all operational actions and provider checks with the MA.

## Reference documents

[Handoff](WI-20261223-ATS-022-handoff.md) under `.claude/config/context-injection-rules.json`, cr, integration review, required tiers 0 and 1. No React changes.

| Tier | References | Purpose |
| --- | --- | --- |
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` | Scope, testing, traceability and terms |
| 1 | `docs/policies/{security-policy,quality-gates}.md`, `docs/architecture/system-design.md` | Review and operating boundaries |
| 2 | [Entry](../../docs/index.md#current-decision-entry), [REQ002](../user/REQ-20261223-ATS-002.md), [REQ031](../user/REQ-20261220-ATS-031.md), [WI121](../user/WI-20261220-ATS-121-summary.md), [WI016](WI-20261223-ATS-016-evidence-pack.md), [WI019](WI-20261223-ATS-019-evidence-pack.md), [WI020](WI-20261223-ATS-020-evidence-pack.md) | Current approval, continuity, test provenance and rollback |

## Evidence pointers

Only this pack and the [summary](../user/WI-20261223-ATS-022-summary.md) were added. Paths below are relative to [the B2 scripts](../../scripts/deployment/b2_evening_live/).

- `continue_server.py` lines 23–45, 62–129 and 165–198 append one KST date, preserve the commissioned service, check all seven receipts and four successful checkpoints, and verify an exact next timer value of 1798034400000000 microseconds. `server.py` lines 51–101 keep manual start disabled and persistence off. `server_worker.py` lines 474–571 require prior inventory continuity, a dated ticket and a fresh claim before publication.
- `continue_route.py` lines 30–53 and 90–151 add the exact authenticated status query and preserve the original handler for exchange. `route_handler.py` lines 119–205 retain the exclusive ticket write and the original receipt checks. The inserted branch returns 204 before 23:30 and then reads the December 23 receipt. The existing read deadline remains January 12, 2027 KST.
- `continue_pc.ps1` lines 4–29 and 35–86 bind a separate hidden interactive task to the existing account and a pinned entry. `continue_pc.py` lines 54–106 require the historic PC evidence and restrict the new work to December 23. `pc_monitor.py` lines 273–306, 343–357 and 378–410 record a claim before the only ticket submission and before an operator alert. The 22:58 trigger cannot resubmit a claimed ticket. The 23:45 trigger can cover a missed observation or an unclaimed alert. An earlier recorded observation precludes another query within this window.

## Commands and tests

On December 23, 2026 KST, `git branch --show-current`, `git rev-parse HEAD` and `git status --short` showed a dirty main at `7fec0b9010a6520ed86d68837b3e370bb53c867a`. `Get-FileHash -Algorithm SHA256 scripts/deployment/b2_evening_live/continue*` identified the local files.

| File | SHA-256 |
| --- | --- |
| continue_server.py | `23ec99e0500630f9df2943cde1bd9b4e7371003bc010dfda31ba1f9cc8552581` |
| continue_pc.ps1 | `8b3a39fb38f19fe385bb2e580ba42a4e5848e4e30910a7b33dcca3dbd6c63416` |
| continue_pc.py | `e1a7e6346b6d5597975b3223b1b642b4b8ddb4a50d701b229143e7167c47f588` |
| continue_route.py | `bc097fcf7eab4750917552e2e6b384a1a8773e682a12e5e57a56541376ff20d7` |

From the scripts directory, CR ran `python -I -S -B -` with an in-memory fixture. Insert the current directory into sys.path, render the pinned handler with `continue_route.render` and load it via `continue_route.load`. Compare DAYS with `continue_pc.m.DAYS` and `continue_server.DAYS`, compare policy and prefix, compare the operations lock and successful dates, then render `server.units` with two documentation IPs. All eight timer rules matched, persistence was false and the new epoch was 1798034400 seconds. The task entry hash matched. Both offer triggers and both observation triggers fell inside their KST windows. Output was `CALENDAR_CLOCK_AND_PINS_OK`.

The same process ran `unittest.defaultTestLoader.loadTestsFromTestCase(test_continue_route.Wire)` with TextTestRunner. All seven tests passed in 0.033 s. No failed attempt occurred in this WI. The MA reported 9 server, 8 PC and 10 route tests passing separately. The seven tests overlap the latter group.

## Risks and rollback

The MA supplied the single-slot scope. Verify the existing cost allowance, including one possible fault alert. A 12,000,000,000-byte limit does not prove a billing outcome. Leave sufficient time before the **22:50 KST** server cutoff for route application, authenticated PC readiness including HTTPS 204, server application and separate verification, PC arming and task readback. The checks are independent. Reconcile a lost response from observed state before any intervention.

If needed before the windows close, disable the new PC task and confirm its state, restore the recognized server files with WI019 rollback before 22:50, and reverse the recognized route exchange before 22:51 if unused. Retain all claims, originals and failure evidence. A disabled task cannot recall an issued ticket. Once any claim exists, preserve it and reconcile the receipt with the stored objects. No private inputs, actual tasks, server, cloud, billing, delivery or restore were checked by CR.
