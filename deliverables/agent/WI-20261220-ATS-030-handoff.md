[WI HEADER]
WI ID: WI-20261220-ATS-030
REQ: REQ-20261220-ATS-010
Agent: qa-integ
Depends On: WI-20261220-ATS-027
Blocks: -

[WI SUMMARY]
Why: Stage 11 design following WI023
Scope (in/out): Implement dedicated offline nginx HOLD renderer, release manifest assembly/verification, route inventory and tests
DoD: Working offline HOLD artifacts and local evidence. Shared build ID from ATS_SALES_RELEASE_ID (lowercase ASCII alphanumeric plus hyphen, 8-64, first alphanumeric). Synthetic local example ats-local-20261220. App loopback 127.0.0.1:18083, GET /api/utils/public-capabilities with data.sales per WI027 TEST HOLD all false. No live enablement.
Constraints/Forbidden: Only assigned code, tests, local outputs and docs. No operational access, credentials, data, external calls, operational changes, scheduler actions, commits or further delegation.

[ACCEPTANCE CRITERIA]
Functional: Trace proposed behavior to actual code, preserve existing trial and review guards, distinguish TEST and LIVE, provide stop and rollback conditions.
Performance: Local focused tests only. No remote claims.
Quality: Validate cross references and assumptions, report blockers and distinguish proposed state from observed state.

[INPUT POINTERS]
Tier 0: docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md, docs/standards/frontend-standards.md
Tier 1: docs/policies/quality-gates.md, docs/policies/security-policy.md, docs/policies/access-control-policy.md, docs/policies/versioning-policy.md
Tier 2: docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md, docs/index.md
REQ/Context: deliverables/user/REQ-20261220-ATS-010.md and WI-20261220-ATS-027 summary and evidence pack
Files: scripts/deployment new sales release tools and tests only

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261220-ATS-030-summary.md in Korean
Agent-facing -> deliverables/agent/WI-20261220-ATS-030-evidence-pack.md in English using create-wi-evidence-pack
Handoff Packet -> deliverables/agent/WI-20261220-ATS-030-handoff.md

[TRACEABILITY REQUIREMENTS]
Date 2026-12-20 KST, local main 2076274 with uncommitted changes. Preserve historical records, cite exact source files and separate previous tests from new checks.
