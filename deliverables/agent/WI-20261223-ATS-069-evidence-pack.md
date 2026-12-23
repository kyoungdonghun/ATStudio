---
version: 1.0
last_updated: 2026-12-23
project: ATS
owner: docops
category: evidence
status: stable
dependencies:
  - path: WI-20261223-ATS-069-handoff.md
    reason: Scope and authority
---

# WI-20261223-ATS-069 · Sales scope audit

## Summary

On December 23, 2026 KST docops reconciled original stages ⑬–⑲ against dated evidence on the Windows working tree, main at bf35a9a with local changes. [Summary](../user/WI-20261223-ATS-069-summary.md) · [Approved local request](../user/REQ-20261223-ATS-012.md).

## Scope and DoD

- [x] Separate original milestones from local sequence labels and conditional work.
- [x] Reconcile stage ⑭ coverage and WI067–068 limits without changing the trial.
- [x] Update only the ⑭ row in [current operations](../../docs/current-operations.md), close the local request and preserve earlier evidence. No successor.

## Reference documents

[Generated handoff](WI-20261223-ATS-069-handoff.md), docops under .claude/config/context-injection-rules.json.

| Tier | Inputs |
| --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md |
| 1 | AGENTS.md, docs/policies/quality-gates.md |
| 2 | docs/index.md, docs/current-operations.md, REQ-20261220-ATS-031, REQ-20261223-ATS-012, WI064–068, sources below |

## Evidence pointers

- [Pre-integration Linux run](../user/WI-20261220-ATS-046-summary.md), [baseline](../user/WI-20261220-ATS-049-summary.md), [⑬](../user/WI-20261220-ATS-057-summary.md) and [⑭](../user/WI-20261220-ATS-065-summary.md). The Linux result predates integration. Windows relay checks do not establish current nginx behavior.
- [Numbering decision](../user/REQ-20261220-ATS-031.md), [early matrix](../user/WI-20261220-ATS-104-summary.md) and [bounded trial](../user/WI-20261220-ATS-121-summary.md). Local REQs 021–030 on December 20 split ⑭ into five implementation and review pairs. Reusing ⑮–⑲ labels overstated progress. The [NHN switch](../user/WI-20261222-ATS-024-summary.md) changes external mail verification.
- [PC](../user/WI-20261223-ATS-010-summary.md), [pricing](../user/WI-20261223-ATS-014-summary.md), [external criteria](../user/WI-20261223-ATS-018-summary.md), [same-host recovery and simulation](../user/WI-20261223-ATS-032-summary.md) and [follow-up](../user/WI-20261223-ATS-050-summary.md). [Route sets](../../scripts/validation/sales_held_check.py#L30) contain 125 initial, 129 journey and 132 pricing operations. The PC edge selects 12 within pricing. Of 171, pricing excludes 37 held operations plus pilot consent and immediate withdrawal. These are different test scopes.
- [Inventory](../user/WI-20261223-ATS-043-summary.md) and [ordinary checks](../user/WI-20261223-ATS-048-summary.md), [second set](../user/WI-20261223-ATS-057-summary.md), [third set](../user/WI-20261223-ATS-065-summary.md). The initial 11 are included in 12. A separate status edit does not count as deletion. No inference of sales readiness from ordinary tests.
- [Original finding](WI-20261223-ATS-064-evidence-pack.md), [recovery](WI-20261223-ATS-066-evidence-pack.md), [server review](WI-20261223-ATS-067-evidence-pack.md), [client review](WI-20261223-ATS-068-evidence-pack.md). [Fixed sales trial](../../src/salesRelease/java/com/atstudio/atstudio/config/RestrictedSales.java#L353) blocks replacement. The service checks and component tests protect future integration. The external trial can retain that restriction.

## Commands and checks

Read local records with Get-Content and rg. Python confirmed 37 unique operations in scripts/validation/sales_held_operations.psv and five disjoint sets covering 1–37. All 76 local link targets in the four audit documents resolved to files. No trailing whitespace was found and git diff --check passed for docs/current-operations.md.

| Evidence | Operation IDs |
| --- | --- |
| WI048 | 4–5, 21, 23, 25, 28–31, 35–37 |
| WI057 | 6–9, 13–14, 16–19 |
| WI065 | 2, 10–12, 24, 32–33 |
| Conditional | 3, 20, 22, 26 |
| Held | 1, 15, 27, 34 |

## Risks and rollback

Evidence review only. WI067 reported 29 server passes and WI068 reported 163 client passes. No new application runs, deployment, external contact, backup checks, schedule changes or Git writes. If superseded, replace only the current ⑭ decision and retain the dated evidence.
