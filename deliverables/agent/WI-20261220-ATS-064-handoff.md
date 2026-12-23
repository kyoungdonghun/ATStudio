[WI HEADER]
WI ID: WI-20261220-ATS-064
REQ: REQ-20261220-ATS-020
Agent: qa-integ
Depends On: 061
Blocks: 065

[WI SUMMARY]
Why: Stage 14 independent review and local synthetic retest
Scope (in/out): Independent review of synthetic test fidelity, proxy, email and billing responses. Correct and add negative tests with packaged runtime.
DoD: Focused tests, preserve restricted and HOLD, check full original coverage, list remaining gates.
Constraints/Forbidden: No remote, operational access, private data, provider, actual mail or payment, Git write or delegation.

[ACCEPTANCE CRITERIA]
Functional: Check consent, authentication, duplicate effects, trial boundary, synthetic-only contract and errors according to work area.
Performance: Local synthetic only
Quality: Focused tests, clear limits and rollback.

[INPUT POINTERS]
Tier 0: docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md, docs/standards/frontend-standards.md
Tier 1: docs/policies/quality-gates.md, docs/policies/security-policy.md, docs/policies/access-control-policy.md, docs/policies/versioning-policy.md
Tier 2: docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md
REQ/Context: deliverables/user/REQ-20261220-ATS-020.md and WI-20261220-ATS-058 through 061 evidence
Files: scripts/sales_isolation, scripts/sales_migration, scripts/deployment, src, frontend, related records

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261220-ATS-064-summary.md in Korean
Agent-facing -> deliverables/agent/WI-20261220-ATS-064-evidence-pack.md in English using create-wi-evidence-pack
Handoff Packet -> deliverables/agent/WI-20261220-ATS-064-handoff.md

[TRACEABILITY REQUIREMENTS]
2026-12-20 KST Windows main 2076274 plus working files. Record commands, findings, checks and limits.
