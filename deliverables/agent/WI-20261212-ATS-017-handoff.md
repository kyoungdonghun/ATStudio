# WI-20261212-ATS-017
REQ: REQ-20261212-ATS-002
Agent: se
Depends On: -
Blocks: 014,015

## WI summary
Prevent B2 queued mail and billing, recurring and cleanup jobs from acting on closing, withdrawn and restored-unreconciled trial identities. Do not impact ordinary sales, administrators or pilot. Coordinate with WI012 single-node work gate. Limit edits to service jobs and their worker dependencies, related tests. No schema, consent flow or erasure edits. Test normal active trial, pending closure, queued work and race cases with local spies and synthetic records. Preserve external-ambiguity protections. No real payment, mail or server connection.

## Acceptance criteria
- [ ] Follow B2 trial control and deletion gates agreed with WI011/012. Show no outbound calls for closing users from each active worker group, avoid holding an unrelated DB lock while simulating providers. Preserve non-B2 worker behavior.
- [ ] Local synthetic data only, no live DB, remote services, credentials, real sends, payments, deployments, Git writes or destructive cleanup outside isolated fixtures. Preserve existing uncommitted work and build/WI-20261212-ATS-007. Never run clean.
- [ ] Bounded reads and reasonable lock scope. Test affected paths and negative cases. No new dependencies, no personal data in logs. Document outstanding coverage.

## Input pointers
Tier 0 docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md
Tier 1 docs/policies/security-policy.md, docs/policies/quality-gates.md
Tier 2 docs/index.md, deliverables/user/REQ-20261212-ATS-002.md, deliverables/agent/WI-20261212-ATS-010-evidence-pack.md, WI004 and WI008 records, .agents/skills/react-best-practices/AGENTS.md, src/main/resources/schema.sql, src/main/java/com/atstudio/atstudio, frontend/src

## Output contract and traceability
deliverables/user/WI-20261212-ATS-017-summary.md in Korean and deliverables/agent/WI-20261212-ATS-017-evidence-pack.md in English via create-wi-evidence-pack. Record scope, files, commands, real results, exclusions, issues and rollback. Keep previous evidence unchanged.
