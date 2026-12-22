# Evidence Pack: WI-20261222-ATS-016

## Summary

Added a synthetic B2 notice renderer and a separate PC ⑮ disclosure for client review.

## Scope / DoD Check

- [x] E4 review copy and separate TEST scope under REQ-20261222-ATS-006.
- [x] Local success and hold cases. No production binding or delivery.

## Reference Documents (Tier 0-2)

[Handoff and input pointers](WI-20261222-ATS-016-handoff.md) under .claude/config/context-injection-rules.json, docops, policy review.

| Tier | Input | Purpose |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | MA scope, language and evidence conventions |
| 1 | docs/policies/{security-policy,quality-gates}.md | Handoff guardrails |
| 2 | docs/index.md, deliverables/user/REQ-20261222-ATS-006.md, WI-20261222-ATS-003-summary.md, WI-20261222-ATS-012-summary.md | Candidate scope and PC limits |

## Evidence Pointers

- [Renderer](../../scripts/deployment/b2_policy/nhn_review.py) uses prepare.render with synthetic lines. It checks the single article and provider row, masks synthetic announcement and effective dates, verifies the HTML text and returns review bytes and hashes only. The PC copy remains separate.
- [Tests](../../scripts/deployment/b2_policy/test_nhn_review.py) cover the notice, draft rejection by bind.review, PC scope and conflicting references.
- [Client review](../user/WI-20261222-ATS-016-summary.md) contains proposed clauses and release questions.

## Commands & Outputs / Tests

Windows, local main at 207627434fa350a8908f9d4eb02d1115a9ce9496 plus working tree, 2026-12-22 KST. Run from repository root.

    python -B scripts/deployment/b2_policy/test_nhn_review.py

First run failed one marketing drift subcase. The original renderer discards marketing line 5. Injecting the stale provider into retained line 18 tested the emitted document. Rerun passed all three tests including six drift subcases.

## Risks / Rollback

No private archive, account, API, schedule, publication, live signup screen, payment, delivery or erasure tested. No legal or contract determination. Review processor overlap, retention, transfers, notice timing and consent before separately approving final text and fresh binding. This module never updates prepare.py or prior evidence. To withdraw, omit the two new Python files and retire this review draft while retaining evidence.
