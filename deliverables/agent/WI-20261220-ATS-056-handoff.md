[WI HEADER]
WI ID: WI-20261220-ATS-056
REQ: REQ-20261220-ATS-018
Agent: qa-integ
Depends On: WI-20261220-ATS-053
Blocks: WI-20261220-ATS-057

[WI SUMMARY]
Why: Stage 13 independent review of local integrated TEST
Scope (in/out): Independently review packaged nginx routing, version and integrity, static serving, write and denial boundaries against the other layers. Fix issues in scripts/deployment/sales_integrated* and corresponding tests.
DoD: Focused tests, preserve restricted and HOLD, check full original coverage, list remaining gates.
Constraints/Forbidden: No remote, operational access, private data, provider, actual mail or payment, Git write or delegation.

[ACCEPTANCE CRITERIA]
Functional: Existing roles, menus and routes mapped, gated external actions and version checks.
Performance: Local synthetic only
Quality: Focused tests, clear limits and rollback.

[INPUT POINTERS]
Tier 0: docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md, docs/standards/frontend-standards.md
Tier 1: docs/policies/quality-gates.md, docs/policies/security-policy.md, docs/policies/access-control-policy.md, docs/policies/versioning-policy.md
Tier 2: docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md
REQ/Context: deliverables/user/REQ-20261220-ATS-018.md and WI-20261220-ATS-050 through 053 evidence
Files: scripts/sales_isolation, scripts/sales_migration, scripts/deployment, src, frontend, related records

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261220-ATS-056-summary.md in Korean
Agent-facing -> deliverables/agent/WI-20261220-ATS-056-evidence-pack.md in English using create-wi-evidence-pack
Handoff Packet -> deliverables/agent/WI-20261220-ATS-056-handoff.md

[TRACEABILITY REQUIREMENTS]
2026-12-20 KST Windows main 2076274 plus working files. Record commands, findings, checks and limits.
