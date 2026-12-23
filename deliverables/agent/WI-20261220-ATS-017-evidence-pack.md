---
version: 1.0
last_updated: 2026-12-20
project: ATS
owner: re
category: evidence-pack
status: stable
related_wi: WI-20261220-ATS-017
---

# WI-20261220-ATS-017 sales watch rehearsal

## Summary and scope

Windows, Python 3.14.3, 2026-12-20 KST. The re agent tested a synthetic seven-night sales policy on shared main `207627434fa350a8908f9d4eb02d1115a9ce9496` with existing working changes.

- [x] Exercise all seven dated observations and refuse missing, stale, inconsistent, failed, replayed and trial evidence.
- [x] Keep the restore decision separate and document post-restore checks.
- [x] Keep all inputs in memory. No native job, DB, private settings, old backup or external action.

## Reference documents

[REQ](../user/REQ-20261220-ATS-006.md), [handoff and injected paths](WI-20261220-ATS-017-handoff.md), [summary](../user/WI-20261220-ATS-017-summary.md). Role re, local validation under `.claude/config/context-injection-rules.json`.

| Tier | Handoff references | Purpose |
| --- | --- | --- |
| 0 | Core principles, development and documentation standards, glossary, evidence pack standard | Traceability and testing |
| 1 | Security, quality gates and access control policies | Scope boundaries |
| 2 | docs/index.md, evaluation template, React guide | Decision entry and reporting. No UI changes |

Context includes [sales readiness](../user/WI-20261219-ATS-020-summary.md), [erasure replay](WI-20261220-ATS-012-evidence-pack.md), [candidate isolation](WI-20261220-ATS-015-evidence-pack.md), windows_roundtrip.py and sales_candidate_loopback.py. Their results are separate.

## Evidence pointers and reproduction

From repository root on Windows run

1. `python -B scripts/validation/synthetic-full-restore/sales_watch.py` returned 0. Each simulated date from 2000-01-01 through 2000-01-07 returned VERIFIED. Summary verified 7, hold false, alerts empty, restore_verified false.
2. `python -B scripts/validation/synthetic-full-restore/test_sales_watch.py -v` returned 0 with 16 passing methods. Initial run from the script directory passed 14 of 15. Null state produced the existing ONLINE_RELEASE_REQUIRED refusal. Corrected the expected code and added a missing timestamp case. `python -B test_sales_watch.py SalesWatchTest.test_bad_shape SalesWatchTest.test_missing_timestamp` passed both before the final run.

[Fixture and verifier](../../scripts/validation/synthetic-full-restore/sales_watch.py) lines 19–81 bind the sales policy, repository and dated run to the same snapshot, dump, manifests and receipt. The existing [released_capture](../../scripts/deployment/backup/online_monitor_evidence.py) checks online evidence. Simulated KST windows use 23:00–23:30 for capture, release and inventory, 23:35–23:40 for observer receipt. These are fixture values only. The observer clock at 23:40 drives Watch from line 84 even on a silent night. A skipped tick becomes an alert on the next tick. Incomplete weeks stay on hold. A failed day cannot be replaced.

[Tests](../../scripts/validation/synthetic-full-restore/test_sales_watch.py) cover exhaustion, absent sources, failed and late release, stale capture, future receipt, conflicting dump and receipt, B2 scope substitution, malformed evidence, false restore status and reuse of a point with refreshed IDs and timing.

## Post-restore checklist

1. Isolate the restore with public access, deliveries, writes, charging, mail and scheduled jobs disabled. Verify the selected point, application and schema identity, dump, inventory and file hashes independently.
2. For a historical trial copy, apply the latest independently retained erasure decisions offline. Reconcile the roster, retained evidence, pending file work, aggregate counts and protected media. Quarantine unresolved items. Never reset control state to pass the sales startup check.
3. Verify fresh sales trial control and absence of trial memberships, queued erasures and trial grants. Compare orders, payments, refunds, subscriptions, licenses, entitlement periods and download counters. Preserve unresolved outcomes and avoid retries until reconciled.
4. Check owner access and cross-account denials under the intended gates. Record the actual restore outcome separately. Require a reviewed release decision before exposing service or restarting any single job owner.

## Risks and rollback

Synthetic records share one process and assume trusted sources. The journal ends at process exit. Before live use, establish separate sales authority, independently authenticated evidence, durable replay protection, independent always-on monitoring outside the service failure domain and an observed alert path including watcher loss. No alert transport, real elapsed week, scheduler installation or actual restore was tested here. Withdraw the two new Python files to retire this drill. There is no service state to revert.
