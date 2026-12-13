# Evidence Pack · WI-20261213-ATS-014

2026-12-13 KST · se · Windows on main 0d2299e with existing changes. [Handoff](WI-20261213-ATS-014-handoff.md) · [REQ003](../user/REQ-20261213-ATS-003.md) · [Summary](../user/WI-20261213-ATS-014-summary.md).

## Scope and references

- [x] Explicit offline enrollment adapter, independent input binding, single-use filesystem claim, transactional service call and post-commit ledger, member and usage reconciliation. No Spring startup, controllers, original JAR edits, real input or external operations.
- Tier 0 docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md. Tier 1 docs/policies/{security-policy,quality-gates}.md. Context rules under .claude/config/context-injection-rules.json for se.
- Tier 2 assignment pointers plus [ADR](../../docs/adr/ADR-20261212-001-b2-trial-membership.md), WI020 evidence, B2TrialConsentIntegrationTest, B2PilotEnrollment, B2TrialWorkGate, B2TrialExclusions, B2TrialService, PilotAccess and B2TestRelease. No UI scope.

## Evidence

New [maintenance folder](../../scripts/deployment/b2_enrollment/README.md) contains the usage contract and the following files.

| Name | SHA-256 |
|---|---|
| PilotMaintenance.java | 40BFAF434B05ADD0242D02C6EFB6AABDA4354F0B4A2F0F7DF11148D0F8C7221C |
| Rehearsal.java | 2F626C22C447B13BA118E692F8CDA717160DAE52FF0A25E05CC3EEA2F0E3200C |
| test_offline.py | D0C684BDA82CA9E6CAC4050952AB1B28E80160306B8B1921030765FA7559322D |

Run `python -I -B -S scripts/deployment/b2_enrollment/test_offline.py` from the root. JDK 17.0.12 with UTC default and pinned H2 2.4.240. The script verifies the saved WI020 JAR, manual SQL and H2 digests and uses temporary directories only under build/WI-20261213-ATS-014. No artifact rebuild. The first 13 scenarios passed, then the expanded 17 passed. Count the latest run only.

Real packaged classes performed admission, work gating, exclusion file sealing and membership writes. Synthetic repositories, policy arguments, a fixed KST trial day, in-memory H2 with a real JDBC transaction and manual three-table schema isolated the test. Scenarios included a clean 30-member seal and replay refusal, missing, incomplete, repeated, mismatched, conflicting plan, dated and hash-drift inputs, duplicate grant, administrator, prior payment, usage drift, existing claim, stale seal, DB rollback after sealing, and changed usage observed after commit.

## Risks and rollback

The callable adapter needs a separate trusted operator to bind the two independently authenticated inputs, an exclusive stable directory, matching classes, policy, clock, shared transaction resources, and the isolated process. The adapter does not establish that trust. No real JPA repository, MySQL, production grant, mail, billing, operator exclusion or Linux durability test. Omit this standalone code for local rollback. After any uncertain write preserve the claim, ledger and database and reconcile before access or further changes.
