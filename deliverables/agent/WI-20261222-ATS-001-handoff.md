[WI HEADER]
WI ID: WI-20261222-ATS-001
REQ: REQ-20261222-ATS-001
Agent: qa-integ
Depends On: -
Blocks: 003

[WI SUMMARY]
Why: Plan AT.M SENS mail retirement before initial roadmap 15 acceptance.
Scope (in/out): Trace application mail producers, Spring settings, frontend, authentication, business and operator event paths, outbox and tests. Map changes, held and reused behavior.
DoD: REQ gates G1-G3, exact references, bounded evidence and implementation actions.
Constraints/Forbidden: Local non-secret source and supplied public references only. Write only the assigned summary and evidence. No code, live checks, configuration, services, costs, messages, sensitive values, Git writes, nested delegation or test execution.

[ACCEPTANCE CRITERIA]
Functional: Every attributable path in scope gets an owner and disposition, with examples and gaps.
Performance: Planning only. Do not infer latency from static evidence.
Quality: Preserve unrelated work. Separate actual implementation, test fixtures, deployment records and later gates.

[INPUT POINTERS]
Tier 0: docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md
Tier 1: docs/policies/security-policy.md, docs/policies/quality-gates.md, docs/policies/access-control-policy.md
Tier 2: docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md, docs/standards/frontend-standards.md
REQ/Context Docs: deliverables/user/REQ-20261222-ATS-001.md, deliverables/user/REQ-20261220-ATS-031.md, deliverables/user/REQ-20261213-ATS-006.md, deliverables/agent/WI-20261220-ATS-139-evidence-pack.md
Files: src, frontend/src, scripts, deploy, relevant acceptance records
Repro/Logs: read-only rg inventory and line references. See REQ for parallel dependencies.

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261222-ATS-001-summary.md :
- Summary, risks, approval points
Agent-facing -> deliverables/agent/WI-20261222-ATS-001-evidence-pack.md :
- Evidence pointers, patch notes, repro & tests, follow-up WI
Handoff Packet -> deliverables/agent/WI-20261222-ATS-001-handoff.md :
- This packet (for traceability)

[TRACEABILITY REQUIREMENTS]
Evidence pointers (files/lines/commands/logs): Required
Tests: If applicable, include test command and results
Rollback (if needed): Document how to revert changes
