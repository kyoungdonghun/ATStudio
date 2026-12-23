[WI HEADER]
WI ID: WI-20261220-ATS-039
REQ: REQ-20261220-ATS-013
Agent: se
Depends On: WI-20261220-ATS-037
Blocks: -

[WI SUMMARY]
Why: Stage 12 offline preparation following 11C
Scope (in/out): Prepare standalone Linux disposable MySQL fixture adapter for 11C synthetic projection with FFmpeg. No services or remote. Test locally including actual rehearsal on Windows if relevant.
DoD: Focused offline tests, preserve ats-local-11c-20261220. No VPS activity or live data.
Constraints/Forbidden: Only assigned code, tests, local outputs and docs. No operational access, credentials, data, external calls, operational changes, scheduler actions, commits or further delegation.

[ACCEPTANCE CRITERIA]
Functional: Trace proposed behavior to actual code, preserve existing trial and review guards, distinguish TEST and LIVE, provide stop and rollback conditions.
Performance: Local focused tests only. No remote claims.
Quality: Validate cross references and assumptions, report blockers and distinguish proposed state from observed state.

[INPUT POINTERS]
Tier 0: docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md, docs/standards/frontend-standards.md
Tier 1: docs/policies/quality-gates.md, docs/policies/security-policy.md, docs/policies/access-control-policy.md, docs/policies/versioning-policy.md
Tier 2: docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md, docs/index.md
REQ/Context: deliverables/user/REQ-20261220-ATS-013.md and WI-20261220-ATS-024 through 037 summary and evidence pack
Files: scripts/sales_isolation/fixture.py and test_fixture.py, minimal portability in scripts/sales_migration if needed

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261220-ATS-039-summary.md in Korean
Agent-facing -> deliverables/agent/WI-20261220-ATS-039-evidence-pack.md in English using create-wi-evidence-pack
Handoff Packet -> deliverables/agent/WI-20261220-ATS-039-handoff.md

[TRACEABILITY REQUIREMENTS]
Date 2026-12-20 KST, local main 2076274 with uncommitted changes. Preserve historical records, cite exact source files and separate previous tests from new checks.




