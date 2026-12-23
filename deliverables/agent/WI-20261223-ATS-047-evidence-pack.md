# Evidence Pack: WI-20261223-ATS-047

## Summary and scope

2026-12-23 KST · DocOps · Windows local working tree, main at 2a37d8d59adde65b9ab0099c6b94745ad971eb1c with concurrent edits.

- [x] Linked operator decisions from [current operations](../../docs/current-operations.md).
- [x] Added [handover](../../deploy/single-vps/runbooks/maintenance.md) and [summary](../user/WI-20261223-ATS-047-summary.md). Preserved prior evidence.

## Reference documents

[Handoff](WI-20261223-ATS-047-handoff.md) under `.claude/config/context-injection-rules.json`, docops documentation, required tiers [0, 1].

| Tier | Inputs | Use |
| --- | --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope and terminology |
| 1 | docs/policies/{security-policy,quality-gates}.md and docs/architecture/system-design.md | Redaction and responsibility |
| 2 | docs/index.md, current operations, [REQ006](../user/REQ-20261223-ATS-006.md), REQ-20261220-ATS-031, WI032 and WI024–031, sales_held_operations.psv, sales-readiness.md | Pilot and future gates. React guidance inapplicable to documentation. |

## Evidence pointers

Compare the MA's [one reservation](WI-20261223-ATS-023-evidence-pack.md) with the earlier operator inventory in WI016. Compare [NHN launcher](../../scripts/nhn_mail/README.md#windows-launcher) and [delay fixture](../../scripts/nhn_mail/trial_faults.py) with [WI045](WI-20261223-ATS-045-evidence-pack.md). MA supplied the delay observation during parallel work. DocOps did not rerun it.

## Commands and tests

`git status -sb`, `git rev-parse HEAD`, scoped Get-Content and rg searches. A wildcard supplied directly to rg failed on Windows. Repeated with directory and glob filters. `git diff --check -- docs/current-operations.md` passed. For each of the four changed Markdown files resolve relative links against the parent directory and compare heading fragments with target headings. All 42 local links and applicable heading checks passed using Python -B with pathlib and re.

## Risks and rollback

No external access, application tests or operational changes. On-call assignments, provider results, restore, financial reconciliation and live response remain unverified. Withdraw only the new link and maintenance guide if superseded. Preserve WI records. Independent review follows in WI050 after WI048 and WI049.
