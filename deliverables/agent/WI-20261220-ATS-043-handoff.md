[WI HEADER]
WI ID: WI-20261220-ATS-043
REQ: REQ-20261220-ATS-014
Agent: qa-integ
Depends On: WI-20261220-ATS-038, 039, 040
Blocks: -

[WI SUMMARY]
Why: Verify local 12A before an independent Linux rehearsal.
Scope (in/out): Independently review and repair package identity, file integrity and portability. After peer fixes, build and verify a distinct 12B archive, retain 12A, report final cross-checks and limits.
DoD: Reproduce issues locally where feasible, add regression evidence, disclose residual risks.
Constraints/Forbidden: No VPS, external services, actual Linux deployment, operating data, scheduler changes, costs, Git writes or delegation. Preserve previous artifacts.

[ACCEPTANCE CRITERIA]
Functional: Fail closed, preserve 11C TEST semantics and pinned artifacts.
Performance: Bounded offline local tests only.
Quality: Check exact assumptions and relevant negative cases. State limits of mocks.

[INPUT POINTERS]
Tier 0: docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md, docs/standards/frontend-standards.md
Tier 1: docs/policies/quality-gates.md, docs/policies/security-policy.md, docs/policies/access-control-policy.md, docs/policies/versioning-policy.md
Tier 2: docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md
REQ/Context: deliverables/user/REQ-20261220-ATS-014.md and WI-20261220-ATS-038 through 040 evidence
Files: scripts/sales_isolation/ pack.py, test_pack.py, build/sales-isolation/*12b*.zip

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261220-ATS-043-summary.md in Korean
Agent-facing -> deliverables/agent/WI-20261220-ATS-043-evidence-pack.md in English using create-wi-evidence-pack
Handoff Packet -> deliverables/agent/WI-20261220-ATS-043-handoff.md

[TRACEABILITY REQUIREMENTS]
2026-12-20 KST Windows main 2076274 plus working files. Record commands, findings, checks and limits.
