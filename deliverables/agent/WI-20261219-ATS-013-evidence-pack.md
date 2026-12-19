# Evidence Pack: WI-20261219-ATS-013

## Summary

2026-12-19 KST. The se agent prepared the constrained service recovery installer on Windows for REQ-20261219-ATS-007. Only the MA may run the installer on the host.

## Scope / DoD Check

- [x] Validate the three service fragments, their existing drop-ins, effective policies, active-site digest, clock, operations lock, backup timer and worker before changing configuration.
- [x] Publish only the three dedicated policy files and refresh the systemd manager. Verify process identity, restart counts, timer and worker records afterwards. Restore changed settings on failed verification.
- [x] Exercise failure branches locally with simulated unit metadata and temporary files.
- [x] The MA confirmed live policy adoption after the separate WI015 and WI016 isolated recovery trials.

## Reference Documents (Tier 0-2)

Context injected under `.claude/config/context-injection-rules.json` for se, operations and verification. The source handoff is `deliverables/agent/WI-20261219-ATS-013-handoff.md`.

| Tier | Document | Reason |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope, code, terminology and evidence |
| 1 | docs/policies/security-policy.md | Restricted metadata |
| 2 | docs/index.md, deliverables/user/REQ-20261219-ATS-007.md | Current scope |
| 2 | deliverables/agent/WI-20261219-ATS-012-evidence-pack.md | Manual recovery baseline |
| 2 | scripts/deployment/b2_evening_live/server_worker.py, build/WI-20261213-ATS-130/actions.py | Shared lock and release controls |

## Evidence Pointers

- `scripts/deployment/b2_recovery/restart.py` checks host state, manages the recovery-only files and verifies adoption.
- `scripts/deployment/b2_recovery/restart_test.py` exercises policy, preflight and reconciliation.

## Commands & Outputs

- Run `python -I -B scripts/deployment/b2_recovery/restart_test.py -v` on Windows. The service manager and Linux-only file operations use substitutes. Initial Windows unlink of an open temporary file failed. Closing it before publication fixed the issue.
- Feed an approved, digest-checked installer with an explicit MODE assignment via isolated Python stdin to the authorized host. CHECK and STATUS are read-only. APPLY and UNDO change the dedicated drop-ins and call only daemon-reload. The operator must first verify independent backup integrity and the rehearsal outcome.

## Tests

Nine cases passed locally. They cover syntax of candidate policies, command allowlist, pending manager changes, active service invariants, historical failure preservation, apply and undo, timer drift, changed process identity and manager reload failure. The first VPS CHECK reported WORKER because it encountered the previous day's failed worker. Added an exact inactive historical failure check preserving the original outcome. No reset is issued.

## MA field acceptance

2026-12-19 20:39 KST, B2 production VPS. Installer SHA-256 `8a16790913dfd76f279d01e4b92ce5a02f1ce68380be138e5f376d0db1555709`. The MA observed CHECK OFF, APPLY ON and STATUS ON with ACTIVE=3 TIMER=23KST PASS at each step.

- The three services retained their PIDs and invocation IDs. Each returned NRestarts=0 and NeedDaemonReload=no. All three use on-failure, direct mode, a five-second delay and at most four starts per three minutes. The application alone prevents restarting after exit 78.
- The timer retained its 23:00 next run and the December 18 worker failure with exit 78 was preserved. The monitor socket was active, the authenticated PC probe returned VERIFIED and the operations lock was free. This did not establish the outcome of the upcoming backup.
- Home and catalog returned 200, a two-byte stream range returned 206, and the original download returned 403 for a ranged GET and 405 for HEAD. WI014 remained READY. No lab residue was found.
- Production services were left running. The isolated trials supply the forced-failure evidence.

## Risks / Rollback

The installer targets the authorized 2026-12-19 pre-22:00 KST session. Within that guard, UNDO removes only the matching `95-atstudio-recovery.conf` files and reloads manager metadata. Outside the window recheck the host identity, schedule and existing state before any further operation. Never restore a stale site configuration or reset the backup failure. A persistent crash loop requires operator intervention once the start limit is reached. The policy does not detect an unresponsive process that remains running.

Do not replay the historical WI111 rollback. Its `Restart=no` and drop-in assumptions predate WI013. Reconcile those checks against the current policy and the WI014 access rules before any future release rollback.
