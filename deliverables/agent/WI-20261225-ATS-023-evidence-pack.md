# Evidence Pack: WI-20261225-ATS-023

## Summary

Under REQ-20261225-ATS-008, PC15 reuses confirmed local disposition with a separate one-off seal and an anonymous retained two-message claim.

## Scope / DoD Check

- [x] Explicit one-off mode and separate confirmation. Missing v2 records never trigger one-off handling.
- [x] Compare both accepted records and closed database evidence. Check the original claim before and after confirmation and during cleanup.
- [x] Keep consumption and the original claim. Reject mixed records, replaced files and interrupted cleanup.

## Reference Documents (Tier 0-2)

Context from [WI handoff](WI-20261225-ATS-023-handoff.md), pg, local disposition, per `.claude/config/context-injection-rules.json`.

| Tier | Document | Reason |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Change scope, evidence and terminology |
| 1 | docs/policies/{security-policy,quality-gates}.md | Data retention and verification |
| 2 | docs/current-operations.md, deliverables/user/REQ-20261225-ATS-004.md, deliverables/agent/WI-20261225-ATS-019-evidence-pack.md | Existing trial boundaries |
| 2 | scripts/nhn_mail/{pc_approval.py,pc_disposition.py,PC-LAUNCHER.md,pc_launcher.py}, scripts/validation/sales_pc | Existing cleanup contract |

## Evidence Pointers

- `scripts/nhn_mail/pc_disposition.py:69-173` separates seal versions, compares enrollment with the original WI-022 claim and preserves the v2 ledger path.
- `scripts/nhn_mail/test_pc_disposition.py:100` tests disposable synthetic trees and confirms that the retained claim contains only day, release, units and reviewed code digest.

## Commands & Outputs

- `git diff --check -- scripts/nhn_mail/pc_disposition.py scripts/nhn_mail/test_pc_disposition.py` passed.

## Tests

- 2026-12-25, pg, local Windows, `python -B scripts/nhn_mail/test_pc_disposition.py` passed 25 tests in 5.812 seconds, including seven one-off tests. Temporary paths and mocked ownership checks only. No provider calls, real credentials, live payments or port use.

## Risks / Rollback

- A partial cleanup leaves the remaining evidence on hold. Never recreate a missing claim or replay a consumed trial. Removed synthetic data is not recoverable from this change.
- To withdraw support, disable the one-off entry and restore the paired implementation and tests with WI-022. Preserve retained evidence and consumption markers.

## Follow-ups

WI-024 owns integrated rehearsal results. External execution remains closed.
