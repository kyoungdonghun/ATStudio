# Evidence Pack: WI-20261219-ATS-014

## Summary

2026-12-19 KST, se, Windows. Prepared a pinned update to the dormant prior UI configuration. It derives the standby bytes from the active site by changing only the selected root. No production release switch is part of this job.

## Scope / DoD Check

- [x] Pin the current site, inactive configuration, test driver, proxy and both asset trees.
- [x] Require the download hold and the reviewed 18 ACL-line differences in the stale file.
- [x] Check read-only mode, failure rejection, reversible inactive exchange and repeated mode handling locally.
- [x] MA completed the VPS checks. No remote work by se.

## Reference Documents (Tier 0–2)

Injected via WI-20261219-ATS-014-handoff.md for se using .claude/config/context-injection-rules.json.

| Tier | Document | Reason |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope, coding and evidence |
| 1 | docs/policies/security-policy.md | No ACL disclosure or credential copies |
| 2 | docs/index.md, deliverables/user/REQ-20261219-ATS-007.md, deliverables/agent/WI-20261219-ATS-012-evidence-pack.md | Current operating boundaries and prior isolated test |
| 2 | scripts/deployment/b2_evening_live/server_worker.py, build/WI-20261213-ATS-130/{actions,rollback}.py | Existing deployment pins, lock, asset and hold contract |

## Evidence Pointers

- scripts/deployment/b2_recovery/fallback.py. SHA-256 7c7a0b7c8c2d7c263a5ead159d884d0ccb4642bdf81062ba937e8feed3b4e6b1.
- scripts/deployment/b2_recovery/test_fallback.py. Local synthetic data only.
- Expected standby SHA-256 df2880d5246f3fc8c3b5cbcde0d387f95b56e9a1897baf5ce151f37cbc7ea5a0.

## Commands & Outputs

Local `python -I -S -B scripts/deployment/b2_recovery/test_fallback.py` passed 9/9. The copied test driver must include the inactive file exactly where the production driver includes the live file. Candidate syntax checking uses sealed, anonymous Linux descriptors. No host addresses enter client output.

### MA field evidence, 2026-12-19 20:28 KST, B2 VPS

MA reported `CHECK STALE` → `APPLY READY HELD_ONLY` → `STATUS READY UNCHANGED`. All three passed `UI_BOTH ACL18 DOWNLOAD_HOLD LIVE_HELD_CANDIDATE_SYNTAX`. An independent comparison found zero differing lines after mapping the live UI root to the prior release. The process IDs and evening backup timer remained unchanged. No live release switch, nginx reload or backup execution occurred in this test.

## Tests

Local mocks cover inactive exchange, a failed post-check and reversal, stale non-ACL drift, changed ACL count, missing download hold, unrelated undo file, failed candidate syntax, active drift during validation and wrong driver. These tests substitute OS checks, nginx, asset verification and services.

## Risks / Rollback

Use only on the authorized host and schedule. Under the operations lock, CHECK must validate before APPLY. STATUS distinguishes READY from STALE. UNDO exchanges the inactive file with its private 0600 slot outside the nginx configuration directory. It intentionally reinstates a stale standby file and must never be used to serve traffic. Reconcile the pair before any retry. The active site is never an exchange operand.

### Runbook for a separately authorized UI rollback

1. Confirm the target host, active release, backup window and current monitor access. Acquire the operations lock, preserve a verified copy of the live bytes, and re-pin changed inputs and the new schedule after review. Do not replay the historical WI130 renderer, raw rollback script, pre-hold exchange file or earlier ACL.
2. Reuse `candidate(active)` on the then-reviewed active bytes. Require exact byte equality with `active-site.conf.wi130-held` after replacing only the UI root. Stop on any other change, including a changed monitor address. Regenerate the standby file first if drift is confirmed.
3. Verify both UI trees, check the exact download-denial block, run nginx syntax tests for the live driver and `nginx.conf.wi130-held-test`, then recheck the locked file identities. Only a separately approved release switch may exchange the live and verified standby bytes and gracefully reload nginx.
4. Verify the selected index and assets, catalog, stream ranges, denied downloads, authenticated monitor access and backup timer. If any check fails, restore the exact pre-switch bytes after confirming the live file still matches the attempted candidate, test and gracefully reload, then repeat verification. Preserve evidence and stop on unknown state.

An older UI may still display download controls even when the server denies them. No claim of a live switch or browser compatibility is made here.
