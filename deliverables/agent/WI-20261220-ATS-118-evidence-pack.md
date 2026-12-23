# Evidence Pack WI-20261220-ATS-118

## Summary and scope
RE, 2026-12-20 KST, local Windows working tree on main 207627434fa350a8908f9d4eb02d1115a9ce9496 with existing changes. REQ-20261220-ATS-031 original step 17. A fresh Java closure fed the sales projection without edits to source state between them. Synthetic scope passed.

## Reference documents
WI-20261220-ATS-118-handoff.md, WI 109, 103, 022 and 111 evidence. MA Tier 0 pointers under docs/standards include core-principles, development-standards, documentation-standards, glossary and frontend-standards. Tier 1 under docs/policies includes quality-gates, security-policy, access-control-policy and versioning-policy. Tier 2 includes docs/index.md, docs/templates/eval-report-template.md and .agents/skills/react-best-practices/AGENTS.md.

## Evidence pointers and changes
- scripts/sales_migration/check_closure.py lines 8–69 and 100–109 use rehearse.isolated(), a temporary Gradle build and project cache, offline JUnit filter, a scoped disposable SQL user, generated WAV and MP3 and two SIGNUP members (IDs 7 and 41). No setup() or prewritten closed state.
- scripts/sales_migration/ClosureProjectionTest.java lines 19–60 recheck datadir over JDBC, verify open startup, use an independent temporary ledger and the real package-private preview and closeTrial. Any billing work fails the test. Complete outcome with two erasures, ledger closed and matching DB head, immediate duplicate denied and ledger head unchanged.
- check_closure.py lines 71–97 pass the verified head to project.transfer and check both rosters, no member rows, cleanup rows, likes or verification tokens, source counters retained and destination counters reset, two unchanged audio hashes, users AUTO_INCREMENT 42, duplicate refusal and valid launch. project.py also compares admin columns except the retired refresh token.

## Commands and tests
From repository root run `python -B -m scripts.sales_migration.check_closure`. The first Java probe failed at the duplicate-close assertion expecting IllegalStateException. Before any startup recheck, B2TrialErasureService.java lines 104 and 273 deny a closed control with BusinessException RESOURCE_NOT_ACCESS. Corrected the test only. Fresh full run exited 0 with Java closure passed and PASS closure -> transfer, 2 erased, 1 admin, 2 audio hashes, counters zero, next ID 42, repeat rejected.

## Risks and rollback
Proof review, retirement and reconciliation are synthetic assumptions. Same host, disposable MySQL, no provider, live data, production release, pilot grant, payment reconciliation or external backup tested. Next ID checked by metadata. Remove only the two new test files to undo the harness. Temporary fixture cleaned on context exit. No service changes or Git writes.

## Follow-up
WI119 consolidates the boundary. Original 18 remains on hold.
