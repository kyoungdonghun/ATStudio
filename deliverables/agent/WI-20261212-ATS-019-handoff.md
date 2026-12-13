[WI HEADER]
WI ID: WI-20261212-ATS-019
REQ: REQ-20261212-ATS-003
Agent: qa-integ
Depends On: -
Blocks: -

[WI SUMMARY]
Compare backend mappings, security gates, billing, authentication and role access vs prior releases, proxy and UI. Reconcile differences and actual locks, run local contract checks.
Local synthetic only. No production, credentials, external services, VCS changes, clean, deployment or edits to existing work.

[ACCEPTANCE CRITERIA]
- [ ] Compare effective paths and distinguish intended differences from regressions.
- [ ] Use bounded checks. Record actual commands, coverage, unverified behavior, blockers and rollback.

[INPUT POINTERS]
Tier 0 docs/standards/core-principles.md, development-standards.md, documentation-standards.md, glossary.md
Tier 1 docs/policies/security-policy.md, quality-gates.md
Tier 2 docs/index.md, docs/ui/atstudio-front-list.md, deliverables/user/REQ-20261212-ATS-001 through 003, WI001-017 evidence, frontend/src, src/main, scripts, .agents/skills/react-best-practices/AGENTS.md

[OUTPUT CONTRACT]
create-wi-evidence-pack in deliverables/agent/WI-20261212-ATS-019-evidence-pack.md and Korean deliverables/user/WI-20261212-ATS-019-summary.md. Trace baselines, candidate and exclusions.
