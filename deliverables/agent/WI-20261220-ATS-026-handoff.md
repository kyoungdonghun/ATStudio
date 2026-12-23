[WI HEADER]
WI ID: WI-20261220-ATS-026
REQ: REQ-20261220-ATS-009
Agent: sa
Depends On: WI-20261220-ATS-023
Blocks: WI-20261220-ATS-027

[WI SUMMARY]
Why: Stage 11 design following WI023
Scope (in/out): Migration design only. Exhaustive machine-checkable classification of 52 core and 10 new tables with data dependencies, files and custody, counters, crash/retry, rollback limits and verification phases.
DoD: An implementation-ready decision and test contract with code evidence and unresolved gates.
Constraints/Forbidden: Only assigned design docs. No operational access, credentials, data, external calls, code/config changes, scheduler actions, commits or further delegation.

[ACCEPTANCE CRITERIA]
Functional: Trace proposed behavior to actual code, preserve existing trial and review guards, distinguish TEST and LIVE, provide stop and rollback conditions.
Performance: Local static checks only. No runtime claims or capacity guesses.
Quality: Validate cross references and assumptions, report blockers and distinguish proposed state from observed state.

[INPUT POINTERS]
Tier 0: docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md
Tier 1: docs/policies/quality-gates.md, docs/policies/security-policy.md, docs/policies/access-control-policy.md, docs/policies/versioning-policy.md
Tier 2: docs/templates/eval-report-template.md, docs/templates/requirements-request-template.md, docs/templates/wi-subagent-handoff-template.md, docs/index.md
REQ/Context: deliverables/user/REQ-20261220-ATS-009.md and WI-20261220-ATS-023 summary and evidence pack
Files: src/main/resources/schema.sql, src/salesCandidate/resources, scripts/validation, docs/design/runtime-storage-operations.md, WI-20261219-ATS-019 and WI-20261220-ATS-010..022

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261220-ATS-026-summary.md in Korean
Agent-facing -> deliverables/agent/WI-20261220-ATS-026-evidence-pack.md in English using create-wi-evidence-pack
Handoff Packet -> deliverables/agent/WI-20261220-ATS-026-handoff.md

[TRACEABILITY REQUIREMENTS]
Date 2026-12-20 KST, local main 2076274 with uncommitted changes. Preserve historical records, cite exact source files and separate previous tests from new checks.
