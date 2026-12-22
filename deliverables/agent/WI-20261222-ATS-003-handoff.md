[WI HEADER]
WI ID: WI-20261222-ATS-003
REQ: REQ-20261222-ATS-001
Agent: sa
Depends On: 001, 002
Blocks: -

[WI SUMMARY]
Why: Plan AT.M SENS mail retirement before initial roadmap 15 acceptance.
Scope (in/out): Consolidate both inventories, cross-check coverage against public provider requirements, decide implementation contract, phased cutover, fallbacks, policies and test matrix. Make user summary the implementation decision record.
DoD: REQ gates G1-G3, exact references, bounded evidence and implementation actions.
Constraints/Forbidden: Local non-secret source and supplied public references only. Write only the assigned summary and evidence. No code, live checks, configuration, services, costs, messages, sensitive values, Git writes, nested delegation or test execution.

[ACCEPTANCE CRITERIA]
Functional: Every attributable path in scope gets an owner and disposition, with examples and gaps.
Performance: Planning only. Do not infer latency from static evidence.
Quality: Preserve unrelated work. Separate actual implementation, test fixtures, deployment records and later gates.

[INPUT POINTERS]
Tier 0: docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md
Tier 1: docs/policies/security-policy.md, docs/policies/quality-gates.md, docs/policies/access-control-policy.md
Tier 2: docs/index.md, docs/templates/eval-report-template.md
REQ/Context Docs: deliverables/user/REQ-20261222-ATS-001.md, deliverables/user/REQ-20261220-ATS-031.md, deliverables/user/REQ-20261213-ATS-006.md, deliverables/agent/WI-20261220-ATS-139-evidence-pack.md
Files: src, frontend/src, scripts, deploy, relevant acceptance records
Repro/Logs: read-only rg inventory and line references. See REQ for parallel dependencies.

Dependencies: deliverables/agent/WI-20261222-ATS-001-evidence-pack.md and WI-20261222-ATS-002-evidence-pack.md. See MA official source bundle and cross-check notes.
Decision coverage: Restrict NHN Email REST v2.1 to approved single-recipient mail via separate checked sender artifacts. Define exact response, delivery, privacy, fail-safe cutover, rollback and regression checks. Preserve old SENS evidence.
[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261222-ATS-003-summary.md :
- Summary, risks, approval points
Agent-facing -> deliverables/agent/WI-20261222-ATS-003-evidence-pack.md :
- Evidence pointers, patch notes, repro & tests, follow-up WI
Handoff Packet -> deliverables/agent/WI-20261222-ATS-003-handoff.md :
- This packet (for traceability)

[TRACEABILITY REQUIREMENTS]
Evidence pointers (files/lines/commands/logs): Required
Tests: If applicable, include test command and results
Rollback (if needed): Document how to revert changes
