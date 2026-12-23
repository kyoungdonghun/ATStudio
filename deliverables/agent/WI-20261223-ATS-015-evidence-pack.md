# Evidence Pack WI-20261223-ATS-015

## Summary

CR corrected replay and response validation in two synthetic rehearsals and verified 58 offline tests on Windows with Python 3.14.3 on 2026-12-23 KST. [Handoff](WI-20261223-ATS-015-handoff.md) · [Summary](../user/WI-20261223-ATS-015-summary.md)

## Scope and DoD

- [x] Reproduce damaged journal and malformed response behavior.
- [x] Check interrupted delivery, duplicates, role coverage, timeouts and bounded reads.
- [x] Coordinate shared harness edits with WI014. Leave release pins and runtime checks to that owner.

## Reference documents

Injected pointers per `.claude/config/context-injection-rules.json`, role `cr`, required tiers [0, 1], independent review.

| Tier | Handoff references | Purpose |
| --- | --- | --- |
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` | Scope and evidence |
| 1 | `docs/policies/{security-policy,quality-gates}.md`, `docs/architecture/system-design.md` | Isolation and review |
| 2 | `docs/index.md#current-decision-entry`, [REQ](../user/REQ-20261223-ATS-001.md), [previous REQ](../user/REQ-20261220-ATS-031.md), [WI121](../user/WI-20261220-ATS-121-summary.md), [WI008](WI-20261223-ATS-008-evidence-pack.md), [WI009](WI-20261223-ATS-009-evidence-pack.md) and scripts below | Prior scope, results and limitations |
| 2 conditional | `.agents/skills/react-best-practices/AGENTS.md` and `docs/standards/frontend-standards.md` | No React changes |

## Evidence pointers and initial failures

- [Delivery rehearsal](../../scripts/validation/synthetic-full-restore/sales_watch_delivery.py) and [tests](../../scripts/validation/synthetic-full-restore/test_sales_watch_delivery.py). Before correction, deleting week and claim rows after an interruption changed the final receipt from false to true on replay. Removing the marker after a clean week also admitted a changed history. A trigger forbidding insertion into week caught an attempted insert on normal replay. Exclusive file creation now identifies the initial writer. Schema, marker and claims commit together. Existing files open read-only. The snapshot checks table presence, marker identity and duplicate dates. Lost replies and mismatched receipts retain separate outcomes.
- [Read harness](../../scripts/validation/sales_read_restart.py) and [tests](../../scripts/validation/test_sales_read_restart.py). Before correction, a 403 with the plan list in its message passed, as did all 58 mocked calls with declared lengths one byte above their actual bodies. The harness now checks [the denial contract](../../src/main/java/com/atstudio/atstudio/config/SecurityConfig.java#L59), integer IDs and declared lengths including conflicting transfer framing. An independent expected call matrix checks actors and routes. Timeouts drain the admitted wave and close its connections.

## Commands and tests

From the repository root, run the following commands.

~~~powershell
python -B -m unittest discover -s scripts/validation/synthetic-full-restore -p "test_sales_watch*.py"
python -B -m unittest discover -s scripts/validation -p test_sales_read_restart.py
Get-FileHash scripts/validation/*sales_read_restart.py,scripts/validation/synthetic-full-restore/*sales_watch_delivery.py
~~~

Initial focused runs passed 47 monitor tests and 10 read tests. The final runs passed 48 and 10 respectively after adding a SQLite authorizer fault and making the role matrix independent. The intentional receipt write denial raised a database error as expected. Reopening showed seven unknown replies and zero receipts. No failed unit test runs.

| File | SHA-256 at final test |
| --- | --- |
| sales_watch_delivery.py | `67b8699ba7633ec386bd7dbdd54a1d14935b5dc6930a57dcfc8fe643cd2cd257` |
| test_sales_watch_delivery.py | `0897f706995fb7d6b8ae557d87b23a858c31746c51f3bf9cb7f368609e4ee999` |
| sales_read_restart.py including WI014 changes | `9a9e55e4b5375a8561a8aa13e5e1734b15556bca0ccdb99a19e7303a61014f64` |
| test_sales_read_restart.py | `1495a7011bc500ff0164d10bc7135b2394d485fb2503734bedb178151f6bdab9` |

## Risks and rollback

The guarantee depends on retaining the SQLite file. Total file loss, process termination, independent external observation, seven elapsed days, real transport, production and sustained load remain untested here. Concurrent reopening may report incomplete initial state and must remain on hold. The exact denial text follows the current fixture and requires review if the application copy changes. WI015 used no live listener or real account. WI014 owns runtime evidence.

To withdraw these checks, revert only WI015 edits to the two delivery files, the read tests, and the `check_read` and `workload.request` checks in the shared harness. Preserve WI014 release selection and all historical records. Keep the rehearsal on hold if the checks are withdrawn. Test directories are temporary.
