[WI HEADER]
WI ID: WI-20261220-ATS-031
REQ: REQ-20261220-ATS-011
Agent: se
Depends On: WI-20261220-ATS-030
Blocks: -

[WI SUMMARY]
Why: Stage 11 design following WI024-030
Scope (in/out): Implement restricted local sales business connection in sales-release with existing purchase/consent/refund and ISRC gates, maintain HOLD default and isolated local synthetic tests
DoD: locally tested sales business and migration contracts, no external actions, preserve HOLD and fail closed. Coordinate restricted interface. Release ID ats-local-11b-20261220.
Constraints/Forbidden: Only assigned code, tests, local outputs and docs. No operational access, credentials, data, external calls, operational changes, scheduler actions, commits or further delegation.

[ACCEPTANCE CRITERIA]
Functional: Trace proposed behavior to actual code, preserve existing trial and review guards, distinguish TEST and LIVE, provide stop and rollback conditions.
Performance: Local focused tests only. No remote claims.
Quality: Validate cross references and assumptions, report blockers and distinguish proposed state from observed state.

[INPUT POINTERS]
Tier 0: docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md, docs/standards/frontend-standards.md
Tier 1: docs/policies/quality-gates.md, docs/policies/security-policy.md, docs/policies/access-control-policy.md, docs/policies/versioning-policy.md
Tier 2: docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md, docs/index.md
REQ/Context: deliverables/user/REQ-20261220-ATS-011.md and WI-20261220-ATS-024 through 030 summary and evidence pack
Files: src/ and build.gradle excluding migration scripts

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261220-ATS-031-summary.md in Korean
Agent-facing -> deliverables/agent/WI-20261220-ATS-031-evidence-pack.md in English using create-wi-evidence-pack
Handoff Packet -> deliverables/agent/WI-20261220-ATS-031-handoff.md

[TRACEABILITY REQUIREMENTS]
Date 2026-12-20 KST, local main 2076274 with uncommitted changes. Preserve historical records, cite exact source files and separate previous tests from new checks.

