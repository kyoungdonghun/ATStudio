# Evidence Pack · WI-20261223-ATS-019

## Summary

SE prepared a fixed-date continuation of the installed WI080 worker. Evidence covers local Windows tests on December 23, 2026. The MA owns target verification, deployment and reconciliation.

## Scope / DoD check

- [x] Preserve the original worker and timer inputs. Append one KST date at 23:00 without changing the policy, service, route, storage or 12,000,000,000-byte daily limit.
- [x] Check the original file digests and commissioned material, all seven authenticated receipts, four successful claim chains, three failures, application JAR and allowed routes before installation.
- [x] Exercise apply, independent verification, failure handling and rollback with synthetic files. A separate field record is required for an actual schedule and for each observed backup outcome.

## Reference documents

[Handoff](WI-20261223-ATS-019-handoff.md) and `.claude/config/context-injection-rules.json` assign SE implementation, required tier 0.

| Tier | Inputs | Use |
| --- | --- | --- |
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` | Scope, code conventions, document language and evidence |
| 1 | `docs/policies/{security-policy,quality-gates}.md`, `docs/architecture/system-design.md` | Operator separation, redaction and validation |
| 2 | [Decision entry](../../docs/index.md#current-decision-entry), [REQ002](../user/REQ-20261223-ATS-002.md), [prior roadmap](../user/REQ-20261220-ATS-031.md), [WI121](../user/WI-20261220-ATS-121-summary.md), [WI016](WI-20261223-ATS-016-evidence-pack.md), [WI080](WI-20261213-ATS-080-evidence-pack.md) | B2 limits, known dates, prior bytes and commissioning contracts |

## Evidence pointers

- [continue_server.py](../../scripts/deployment/b2_evening_live/continue_server.py) contains the original operator-supplied file pins, `worker_bytes`, `plan`, `history`, `schedule`, `switch` and the CLI. SHA-256 `23ec99e0500630f9df2943cde1bd9b4e7371003bc010dfda31ba1f9cc8552581`.
- [test_continue_server.py](../../scripts/deployment/b2_evening_live/test_continue_server.py) uses synthetic files in a temporary directory and simulated systemd, application and route checks. SHA-256 `e0abd54d818e335d8607327f835fa6910bdea6e915d139e8b61f45d603dd6455`.
- [User summary](../user/WI-20261223-ATS-019-summary.md). Existing `server.py`, `server_worker.py`, `server_recovery.py`, historical evidence and commissioned content remain unchanged by this local work.

## Commands and tests

Run `python -I -S -B scripts/deployment/b2_evening_live/test_continue_server.py -v` from the repository root. Nine tests passed in 1.631 s. They cover the exact worker calendar, timer generation, commission preservation, prior claims and evidence mutations, unexpected dates, source and IP drift, overrides, unexpected next trigger, rollback after a failed postcondition, mixed file versions and the time limit. The MA supplied the observed expired timer value of 18446744073709551615 microseconds. The new expected value is 1798034400000000. These tests simulate both D-Bus readings.

Use `Get-FileHash -Algorithm SHA256 scripts/deployment/b2_evening_live/*continue_server.py` to identify the scripts. An initial read-only PowerShell indexing command rejected nested ranges. Joining the index ranges corrected it. A shell wildcard for a historical evidence file failed on Windows and a nonexistent optional search path produced a diagnostic. A directory search with a glob and the existing deployment paths resolved both. No failed deployment or real capture occurred in this assignment.

## Operator use and rollback

On the approved target only, transfer the pinned script into a private root-owned directory. Run separate processes before **22:50 KST on December 23**, ahead of the first possible ticket. The examples assume the working directory contains the pinned script.

1. Run `/usr/bin/python3 -I -S -B ./continue_server.py check`. Require the pre-existing enabled timer with no next trigger, the inactive backup service and an intact history. The updater checks DNS and effective routes. It does not contact the object store.
2. After PC and route cross-checks, run `/usr/bin/python3 -I -S -B ./continue_server.py apply` once. The operations lock excludes concurrent captures. Original worker, timer and commission bytes are saved under `/usr/local/lib/atstudio-b2-evening/previous-20261223`. The updater stops the timer, atomically replaces each file, reloads systemd and starts the timer. No backup service start is requested.
3. Run `/usr/bin/python3 -I -S -B ./continue_server.py verify` separately. Check the worker digest `eb5139bf5577f018758555e13044cb646445362ec0bf4932966ffeeb34f4696f`, exact next time, PC readiness and route. Existing dates remain past, with `Persistent=false`. The original unit descriptions still say seven evenings.
4. For a failed switch the updater attempts restoration only with recognized bytes, an inactive service and time remaining. On transport loss reconcile the actual timer, installed files and receipts before action. If restoration is needed within the same window, use `/usr/bin/python3 -I -S -B ./continue_server.py rollback`. It requires pinned originals and recognized current versions. Preserve the private originals, claims, failures and receipts. A previous originals directory blocks another apply. PC and route rollback are independent.

## Limits and recovery

The actual worker verifies remote listing continuity against the December 19 checkpoint at capture time. Any uncertainty after publication requires separate read-only reconciliation. The byte limit does not establish a monetary charge. The updater does not test the PC, issue a ticket, run the backup, validate a provider bill or exercise service recovery.

The original offline [server_recovery.py](../../scripts/deployment/b2_evening_live/server_recovery.py) imports the worker calendar. For authorized quarantine recovery of December 23, prepare an isolated copy of the original WI080 recovery tree. In that copy use `continue_server.worker_bytes(original_worker_bytes)` as the contents of `server_worker.py`. Verify the extended worker digest above, import the recovery module in a fresh process and check `server_recovery.w.DAYS == continue_server.DAYS`. Supply the authenticated initial anchor, independently verified day receipt, separate read-only stores and fresh output path to `server_recovery.quarantine`. Retain the requirement for an independent current exclusion witness and replay before reopening. No recovery of real data was performed.
