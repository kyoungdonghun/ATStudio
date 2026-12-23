[WI HEADER]
WI ID: WI-20261220-ATS-136
REQ: REQ-20261220-ATS-031
Agent: qa-fe
Depends On: 131,132
Blocks: 139

[WI SUMMARY]
Why: Original roadmap 14 to 17 sales transition. Keep 18 on HOLD.
Scope (in/out): Original 15 approved PC-only integration. Wire the real React checkout and SDK with WI132 in a dedicated TEST build. One exact PC loopback origin and trial scope. No actual mail, credentials or provider calls during preparation.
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
User-facing -> deliverables/user/WI-20261220-ATS-136-summary.md :
- Summary, risks, approval points
Agent-facing -> deliverables/agent/WI-20261220-ATS-136-evidence-pack.md :
- Evidence pointers, patch notes, repro & tests, follow-up WI
Handoff Packet -> deliverables/agent/WI-20261220-ATS-136-handoff.md :
- This packet (for traceability)

[TRACEABILITY REQUIREMENTS]
Evidence pointers (files/lines/commands/logs): Required
Tests: If applicable, include test command and results
Rollback (if needed): Document how to revert changes
