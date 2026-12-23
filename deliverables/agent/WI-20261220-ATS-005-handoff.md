[WI HEADER]
WI ID: WI-20261220-ATS-005
REQ: REQ-20261220-ATS-002
Agent: qa-integ
Session: none
Depends On: WI-20261220-ATS-001 to 003
Blocks: -
[WI SUMMARY]
Why: Stage 7 local integrated rehearsal.
Scope (in/out): Add candidate integration regression linking real synthetic purchase/renewal outcomes and resulting billing notices or outbox in isolated H2. Own Java test files only. Offline Gradle.
DoD: Trace actual data and gates. Reproduce defects, repair test infrastructure only, add regressions and retest.
Constraints/Forbidden: Synthetic local only. Preserve operational, backup, transaction and B2 boundaries. No external requests, secrets, Git writes or unrelated edits. No delegation.
[ACCEPTANCE CRITERIA]
Functional: Paid period, approval time, retries, cancellation, evidence, settlement and legacy behavior agree.
Performance: No external load.
Quality: Explicit paths, checked examples, regression tests and remaining limits.
[INPUT POINTERS]
Tier 0: docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md, docs/standards/evidence-pack-standard.md
Tier 1: docs/policies/security-policy.md, docs/policies/quality-gates.md, docs/policies/access-control-policy.md
Tier 2: docs/templates/eval-report-template.md, docs/index.md, docs/design/api-spec.md, deliverables/agent/WI-20261220-ATS-003-evidence-pack.md, docs/ui/, .agents/skills/react-best-practices/AGENTS.md, docs/standards/frontend-standards.md
REQ/Context: deliverables/user/REQ-20261220-ATS-002.md, deliverables/agent/WI-20261219-ATS-030-evidence-pack.md and 040-045, deliverables/user/WI-20261219-ATS-043-summary.md
Files: frontend/src, src/main, src/salesCandidate, src/salesCandidateTest, src/test
Repro: Local Vitest or offline Gradle salesCandidate only.
[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261220-ATS-005-summary.md in Korean
Agent-facing -> deliverables/agent/WI-20261220-ATS-005-evidence-pack.md via create-wi-evidence-pack
Handoff Packet -> deliverables/agent/WI-20261220-ATS-005-handoff.md
[TRACEABILITY REQUIREMENTS]
Record defects, evidence pointers, tests, limitations, rollback. Preserve other edits on main 2076274.
