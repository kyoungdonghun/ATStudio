# Evidence Pack WI-20261223-ATS-008

## Summary

RE validated local alert reception and durable suppression of duplicate attempts on Windows with Python 3.14.3 on 2026-12-23. [Handoff](WI-20261223-ATS-008-handoff.md) and [summary](../user/WI-20261223-ATS-008-summary.md).

## Scope and DoD

- [x] Reuse the existing seven simulated KST review dates, including terminal silence.
- [x] Persist synthetic claims, compare observer receipts separately from replies and reopen without another delivery attempt.
- [x] Run targeted tests without transport, real inputs or scheduler changes.

## Reference documents

Handoff pointers per .claude/config/context-injection-rules.json, re, reliability testing, required tier 0.

| Tier | References | Purpose |
| --- | --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope, quality and terms |
| 1 | docs/policies/{security-policy,quality-gates}.md and docs/architecture/system-design.md | Isolation and gates |
| 2 | docs/index.md#current-decision-entry, [REQ](../user/REQ-20261223-ATS-001.md), [previous REQ](../user/REQ-20261220-ATS-031.md), [WI121](../user/WI-20261220-ATS-121-summary.md), [WI003](WI-20261223-ATS-003-evidence-pack.md), scripts/validation/synthetic-full-restore | Authorization, historical limits and watch fixtures |
| 2 conditional | .agents/skills/react-best-practices/AGENTS.md and docs/standards/frontend-standards.md | No React work |

## Evidence pointers

- [sales_watch_delivery.py](../../scripts/validation/synthetic-full-restore/sales_watch_delivery.py) binds the full closed history to one week. The first commit consumes every alert claim. Receipt and reply commit separately. An interruption after claiming can leave unresolved dates. Reopening never retries them.
- [test_sales_watch_delivery.py](../../scripts/validation/synthetic-full-restore/test_sales_watch_delivery.py) covers clean history, gaps, invalid evidence, seven alerts with insert guards, both interruption points, altered receipts, changed history and a missing claim.

## Commands and tests

From scripts/validation/synthetic-full-restore run python -B -m unittest test_sales_watch_delivery (initial 7/7). After adding missing-claim coverage and committing claims together, python -B -m unittest discover -p 'test_sales_watch*.py' passed 42/42 including eight new tests. No failed test attempts.

## Risks and rollback

One disposable database models separate transactions. Restart means closing and reopening SQLite. Physical isolation, process termination, total database loss, independent scheduling, seven elapsed days, actual dispatch and restore remain untested. Keep external actions disabled. Withdraw only the two new Python files to revert the rehearsal. TemporaryDirectory cleans the test database. Retain the audit documents.
