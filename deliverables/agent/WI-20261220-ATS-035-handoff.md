[WI HEADER]
WI ID: WI-20261220-ATS-035
REQ: REQ-20261220-ATS-012
Agent: cr
Depends On: WI-20261220-ATS-031, 032, 033
Blocks: WI-20261220-ATS-037

[WI SUMMARY]
Why: Stage 11 design independent audit WI024-033
Scope (in/out): Review transfer integrity, evidence, schema, counters, rollback, stale projected data and failure/restart behavior. Fix issues and test with disposable local MySQL only.
DoD: locally tested sales business and migration contracts, no external actions, preserve HOLD and fail closed. Coordinate restricted interface. Release ID ats-local-11c-20261220.
Constraints/Forbidden: Only assigned code, tests, local outputs and docs. No operational access, credentials, data, external calls, operational changes, scheduler actions, commits or further delegation.

[ACCEPTANCE CRITERIA]
Functional: Trace proposed behavior to actual code, preserve existing trial and review guards, distinguish TEST and LIVE, provide stop and rollback conditions.
Performance: Local focused tests only. No remote claims.
Quality: Validate cross references and assumptions, report blockers and distinguish proposed state from observed state.

[INPUT POINTERS]
Tier 0: docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md, docs/standards/frontend-standards.md
Tier 1: docs/policies/quality-gates.md, docs/policies/security-policy.md, docs/policies/access-control-policy.md, docs/policies/versioning-policy.md
Tier 2: docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md, docs/index.md
REQ/Context: deliverables/user/REQ-20261220-ATS-012.md and WI-20261220-ATS-024 through 033 summary and evidence pack
Files: scripts/sales_migration/ and associated local tests only

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261220-ATS-035-summary.md in Korean
Agent-facing -> deliverables/agent/WI-20261220-ATS-035-evidence-pack.md in English using create-wi-evidence-pack
Handoff Packet -> deliverables/agent/WI-20261220-ATS-035-handoff.md

[TRACEABILITY REQUIREMENTS]
Date 2026-12-20 KST, local main 2076274 with uncommitted changes. Preserve historical records, cite exact source files and separate previous tests from new checks.


