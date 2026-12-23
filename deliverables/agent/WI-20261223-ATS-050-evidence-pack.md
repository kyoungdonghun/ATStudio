# Evidence Pack · WI-20261223-ATS-050

## Summary and scope

2026-12-23 KST · qa-integ · Windows main `2a37d8d59adde65b9ab0099c6b94745ad971eb1c` with concurrent edits. [Summary](../user/WI-20261223-ATS-050-summary.md) · [Handoff](WI-20261223-ATS-050-handoff.md)

- [x] Independently challenge [WI047](WI-20261223-ATS-047-evidence-pack.md) incident decisions and retest the edited guide.
- [x] Reconcile [WI048](WI-20261223-ATS-048-evidence-pack.md) and [WI049](WI-20261223-ATS-049-evidence-pack.md) against WI043–046. Close only local [REQ006](../user/REQ-20261223-ATS-006.md). No successor WI.

## Reference documents

Applied `.claude/config/context-injection-rules.json`, qa-integ [0, 1], integration and documentation review.

| Tier | Handoff inputs and purpose |
| --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md for scope, references and terminology |
| 1 | docs/policies/{security-policy,quality-gates}.md and docs/architecture/system-design.md for privacy and review |
| 2 | [Index](../../docs/index.md#current-decision-entry), [operations](../../docs/current-operations.md), REQ006, [roadmap](../user/REQ-20261220-ATS-031.md), [WI032](../user/WI-20261223-ATS-032-summary.md) and WI024–031 packs, sales_held_operations.psv and [recovery](../../deploy/single-vps/runbooks/sales-readiness.md) for prior evidence and operating limits. React guidance conditional, no UI edits. |

## Evidence, commands and tests

1. `git status -sb`, `git rev-parse HEAD`, scoped Get-Content and rg. Replaced an invalid PowerShell brace glob with an rg directory filter. In the [guide](../../deploy/single-vps/runbooks/maintenance.md) separated normal [application supervision](../../deploy/single-vps/systemd/atstudio.service) from replacement admission. A restarting writer still requires fencing. Missing access or contacts go to the owner. Exposure and cost warnings hold downloads or expansion. [WI023](WI-20261223-ATS-023-evidence-pack.md) establishes only one scheduled capture. Silence or incomplete evidence after the last poll leaves the outcome unresolved.
2. Late callbacks require ledger comparison before action. WI045 and WI049 show accepted signup mail with a rolled-back account and an application 403, and an unknown notice with one paid mock order. Clarified the fresh reservation and approval for another TEST. Updated only WI049 summary and pack status after reviewer completion.
3. `python -ISB -` with ElementTree and csv over `build/wi044/test-results/test/TEST-*HeldBrowserTest.xml` and the PSV. Match successful UI method and path to inventory rows, using 1 for IDs and COMPANY_CERT_GUIDE for the key. Count distinct DATABASE lines. Confirmed 25 checkpoints and 12 unique rows (4, 5, 21, 23, 25, 28–31, 35–37) including WI044's 11. WI046 owns the 1,728 reads over 308.656 s. WI049 checked totals and simulated timing. WI032's shorter run and separate recovery exercise stand independently.
4. Linked the follow-up from current operations. Reversed only WI050's single index line to preserve earlier edits. `Get-FileHash docs/index.md` matched the pre-work SHA-256 `0703fa6509f4a2cd859a13814a72e72e736b2688c029ab12c07a74e0e92f1be1`. Checked the preserved index entry (lines 19–34), current operations, guide, REQ006, WI043–050 summaries and WI049–050 packs with pathlib and re. All 120 local links resolved, including 32 heading or line anchors. No target was ignored by `git check-ignore --stdin`. Ten decision text checks passed for access, escalation, exposure, cost, receipt, callback, mail, signup, restart and return. `git diff --check -- docs/current-operations.md` passed.

## Risks and rollback

These are document, fixture report and local link checks only. No new service test, live evidence, monitoring, access change or schedule action. To withdraw the update, undo only WI050 guide and current operations edits, status fields and local closure, retaining original evidence and any later decisions.
