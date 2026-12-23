[WI HEADER]
WI ID: WI-20261220-ATS-100
REQ: REQ-20261220-ATS-030
Agent: qa
Depends On: 097, 098, 099
Blocks: -

[WI SUMMARY]
Why: Independent local review of increased price renewal settlement and access.
Scope (in/out): Reconcile WIs 097 through 099 for final local review. Run offline release regression following WI-092 and inspect candidate reports, state limitations and close REQ-030. Only 100 records and REQ status.
DoD: Evidence of defects or sound logic, pointed remediation or tests, explicit limits.
Constraints/Forbidden: Only local synthetic data. No production, backups, remote calls, real billing, real mail, Git writes, secrets or nested delegation.
[ACCEPTANCE CRITERIA]
Functional: Reconcile price, period, single settlement, account entitlements and notices as applicable.
Performance: Local offline tests only by designated owner.
Quality: Preserve unrelated work. Document original failures, narrow verification and residual risks.
[INPUT POINTERS]


Tier 0: docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md, docs/standards/frontend-standards.md
Tier 1: docs/policies/quality-gates.md, docs/policies/security-policy.md, docs/policies/access-control-policy.md, docs/policies/versioning-policy.md
Tier 2: docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md
REQ/Context: deliverables/user/REQ-20261220-ATS-030.md and WI-20261220-ATS-057 through 096 evidence
Files: scripts/sales_isolation, scripts/sales_migration, scripts/deployment, src, frontend, related records

Repro: see WI-20261220-ATS-096-evidence-pack.md.
[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261220-ATS-100-summary.md :
- Summary, risks, approval points
Agent-facing -> deliverables/agent/WI-20261220-ATS-100-evidence-pack.md :
- Evidence pointers, patch notes, repro & tests, follow-up WI
Handoff Packet -> deliverables/agent/WI-20261220-ATS-100-handoff.md :
- This packet (for traceability)

[TRACEABILITY REQUIREMENTS]
Evidence pointers (files/lines/commands/logs): Required
Tests: If applicable, include test command and results
Rollback (if needed): Document how to revert changes
