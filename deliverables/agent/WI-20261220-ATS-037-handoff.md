[WI HEADER]
WI ID: WI-20261220-ATS-037
REQ: REQ-20261220-ATS-012
Agent: qa-integ
Depends On: WI-20261220-ATS-034, 035, 036
Blocks: -

[WI SUMMARY]
Why: Stage 11 design independent audit WI024-033
Scope (in/out): Verify immutable final bundle, controller and proxy compatibility, evidence and limits across independent reviews. Confirm the MA integrated run and include the local reproduction procedure and any remaining risks. No source edits.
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
REQ/Context: deliverables/user/REQ-20261220-ATS-012.md and WI-20261220-ATS-024 through 036 summary and evidence pack
Files: WI037 evidence and summary. Read-only integration review of src/salesRelease, scripts/sales_migration, scripts/deployment/sales_release*, frontend/src/salesRelease, build/sales-bundles.

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261220-ATS-037-summary.md in Korean
Agent-facing -> deliverables/agent/WI-20261220-ATS-037-evidence-pack.md in English using create-wi-evidence-pack
Handoff Packet -> deliverables/agent/WI-20261220-ATS-037-handoff.md

[TRACEABILITY REQUIREMENTS]
Date 2026-12-20 KST, local main 2076274 with uncommitted changes. Preserve historical records, cite exact source files and separate previous tests from new checks.



