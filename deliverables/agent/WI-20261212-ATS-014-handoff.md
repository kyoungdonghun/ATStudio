# WI-20261212-ATS-014
REQ: REQ-20261212-ATS-002
Agent: qa-integ
Depends On: 011,012,013,017
Blocks: 016

## WI summary
Own local cross-layer integration with synthetic fixtures under B2 marker and frontend. Exercise all relevant WI010 gates, real browser where possible, pre-existing tokens, opt-out, withdrawal, same identity fresh signup, grant preservation and expiration, unrelated rights. Check API contract and compute candidate identity. Do not contact providers. Coordinate isolated builds with other agents. Report any gaps, fixes to owners and retest final code.

## Acceptance criteria
- [ ] Follow user-authorized B2-only requirements and WI010 acceptance rows. Check signed-in and unauthenticated paths and unrelated pilot and sales behavior. Review the final interfaces against source.
- [ ] Local synthetic data only, no live DB, remote services, credentials, real sends, payments, deployments, Git writes or destructive cleanup outside isolated fixtures. Preserve existing uncommitted work and build/WI-20261212-ATS-007. Never run clean.
- [ ] Bounded reads and reasonable lock scope. Test affected paths and negative cases. No new dependencies, no personal data in logs. Document outstanding coverage.

## Input pointers
Tier 0 docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md
Tier 1 docs/policies/security-policy.md, docs/policies/quality-gates.md
Tier 2 docs/index.md, deliverables/user/REQ-20261212-ATS-002.md, deliverables/agent/WI-20261212-ATS-010-evidence-pack.md, WI004 and WI008 records, .agents/skills/react-best-practices/AGENTS.md, src/main/resources/schema.sql, src/main/java/com/atstudio/atstudio, frontend/src

## Output contract and traceability
deliverables/user/WI-20261212-ATS-014-summary.md in Korean and deliverables/agent/WI-20261212-ATS-014-evidence-pack.md in English via create-wi-evidence-pack. Record scope, files, commands, real results, exclusions, issues and rollback. Keep previous evidence unchanged.
