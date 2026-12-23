[WI HEADER]
WI ID: WI-20261220-ATS-142
REQ: REQ-20261220-ATS-031
Agent: se
Depends On: 130,131,140
Blocks: 139

[WI SUMMARY]
Why: Original roadmap 14 to 17 sales transition. Keep 18 on HOLD.
Scope (in/out): Original 15 dedicated PC-only SENS relay for operator-approved test. Private user-run official sender configuration, exact recipient and service pins, one auth and one matched TEST success only. No real submissions or secret access in development. Keep existing tools intact.
DoD: Evidence of defects or sound logic, pointed remediation or tests, explicit limits.
Constraints/Forbidden: Only local synthetic data. No production, live backups, remote calls, real billing, real mail, Git writes, secrets or nested delegation.
[ACCEPTANCE CRITERIA]
Functional: Reconcile real source and runtime gates, existing features and evidence, track remaining boundaries.
Performance: Local offline tests only by designated owner.
Quality: Preserve unrelated work. Document original failures, narrow verification and residual risks.
[INPUT POINTERS]


Tier 0: docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md, docs/standards/frontend-standards.md
Tier 1: docs/policies/quality-gates.md, docs/policies/security-policy.md, docs/policies/access-control-policy.md, docs/policies/versioning-policy.md
Tier 2: docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md
REQ/Context: deliverables/user/REQ-20261220-ATS-031.md and WI-20261220-ATS-057 through 100 evidence
Files: scripts/sales_isolation, scripts/sales_migration, scripts/deployment, src, frontend, related records

Repro: see WI-20261220-ATS-100-evidence-pack.md.
[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261220-ATS-142-summary.md :
- Summary, risks, approval points
Agent-facing -> deliverables/agent/WI-20261220-ATS-142-evidence-pack.md :
- Evidence pointers, patch notes, repro & tests, follow-up WI
Handoff Packet -> deliverables/agent/WI-20261220-ATS-142-handoff.md :
- This packet (for traceability)

[TRACEABILITY REQUIREMENTS]
Evidence pointers (files/lines/commands/logs): Required
Tests: If applicable, include test command and results
Rollback (if needed): Document how to revert changes
