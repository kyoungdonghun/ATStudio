# WI-20261220-ATS-044 · Ubuntu synthetic runner

Windows, 2026-12-20 KST, main 2076274 with local changes, se. [REQ](../user/REQ-20261220-ATS-015.md) · [handoff](WI-20261220-ATS-044-handoff.md) · [summary](../user/WI-20261220-ATS-044-summary.md)

## Scope and inputs

Tier 0 core, development, documentation, glossary and frontend standards. Tier 1 quality gates, security, access and versioning policies. Tier 2 index, evaluation and React references per the handoff and .claude/config/context-injection-rules.json. Baseline WI041–043. Only local tooling, synthetic Windows verification and new archive. No remote activity by this assignee.

## Evidence

- scripts/sales_isolation/preflight.py verifies the Java 17 source compiler module used by java Hash.java, without requiring a standalone compiler binary. database_root and bind_identity require the supervisor-provided fresh disk bind at /var/lib/mysql. The external supervisor owns mount and PID isolation.
- fixture.py rechecks the mount before initializing MySQL. It passes the scratch identity through the scrubbed environment and reports sanitized exception type, errno and line numbers. README.md and pack.py pin the updated inputs. No application or proxy changes.
- A Windows text encoding error left an empty README in preliminary 12c. Preserved that archive as .zip.rejected. Restored the prior README from the 12B ZIP, edited explicitly as UTF-8 and repinned. Use only build/sales-isolation/ats-local-11c-20261220-12c1.zip, SHA-256 fbe1bfd9975872fd37fa3281f7323314ff4fda8df27e45cd21d3bf85f564150f. Both python -B scripts/sales_isolation/pack.py assemble and verify reported that digest.
- python -B -m unittest discover -s scripts/sales_isolation passed 29 of 30 on first run including the actual disposable Windows MySQL fixture. test_pack.py expected the old 12B filename. Changed the expectation and added required README markers. python -B scripts/sales_isolation/test_pack.py passed 10/10. python -B scripts/sales_isolation/test_preflight.py passed 12/12.

## Risk and rollback

Stop on missing or inconsistent scratch evidence. Never derive the supervisor marker from an existing DB path. Withdraw the new archive if necessary. Linux behavior and cleanup require separate MA evidence under WI046.
