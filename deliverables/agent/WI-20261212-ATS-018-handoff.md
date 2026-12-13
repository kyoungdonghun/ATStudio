[WI HEADER]
WI ID: WI-20261212-ATS-018
REQ: REQ-20261212-ATS-003
Agent: qa-fe
Depends On: -
Blocks: -

[WI SUMMARY]
Compare September product and December sales UI with B2 candidate. Inspect navigation, actions and feature flags beyond route counts. Provide role matrix, evidence and explicit exclusions.
Local synthetic only. No production, credentials, external services, VCS changes, clean, deployment or edits to existing work.

[ACCEPTANCE CRITERIA]
- [ ] Compare effective paths and distinguish intended differences from regressions.
- [ ] Use bounded checks. Record actual commands, coverage, unverified behavior, blockers and rollback.

[INPUT POINTERS]
Tier 0 docs/standards/core-principles.md, development-standards.md, documentation-standards.md, glossary.md
Tier 1 docs/policies/security-policy.md, quality-gates.md
Tier 2 docs/index.md, docs/ui/atstudio-front-list.md, deliverables/user/REQ-20261212-ATS-001 through 003, WI001-017 evidence, frontend/src, src/main, scripts, .agents/skills/react-best-practices/AGENTS.md

[OUTPUT CONTRACT]
create-wi-evidence-pack in deliverables/agent/WI-20261212-ATS-018-evidence-pack.md and Korean deliverables/user/WI-20261212-ATS-018-summary.md. Trace baselines, candidate and exclusions.
