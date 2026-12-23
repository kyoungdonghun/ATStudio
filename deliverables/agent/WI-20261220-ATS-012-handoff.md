[WI HEADER]
WI ID: WI-20261220-ATS-012
REQ: REQ-20261220-ATS-005
Agent: cr
Session: none
Depends On: WI-20261220-ATS-010 to 011
Blocks: -
[WI SUMMARY]
Why: Independent review and repair of isolated stage 8 trial exit rehearsal.
Scope (in/out): Independently review the WI010 fixture and rehearsal. Own only B2TrialErasureMysqlFixture.java and rehearse_b2_erasure.py. Check repeat reset after genuine new activity (even if original counts coincide), failure rollback and protected profiles, exact 52 to 62 inventory and data preservation. No product edits. Run the full isolated rehearsal after coordinating WI013/014. Keep changes minimal.
DoD: Trace actual data and gates. Reproduce defects, repair confirmed issues within scope, add regressions and retest.
Constraints/Forbidden: Synthetic local only. Preserve operational, backup, transaction and B2 boundaries. No external requests, secrets, Git writes or unrelated edits. No delegation.
[ACCEPTANCE CRITERIA]
Functional: Prioritize no resurrection, unresolved payment holds, file and administrator preservation, repeat safety.
Performance: No external load.
Quality: Explicit paths, checked examples, regression tests and remaining limits.
[INPUT POINTERS]
Tier 0: docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md, docs/standards/evidence-pack-standard.md
Tier 1: docs/policies/security-policy.md, docs/policies/quality-gates.md, docs/policies/access-control-policy.md
Tier 2: docs/templates/eval-report-template.md, docs/index.md, deliverables/agent/WI-20261220-ATS-004-evidence-pack.md and 005-006, docs/design/api-spec.md, deliverables/agent/WI-20261220-ATS-003-evidence-pack.md, docs/ui/, .agents/skills/react-best-practices/AGENTS.md, docs/standards/frontend-standards.md
REQ/Context: deliverables/user/REQ-20261220-ATS-005.md, deliverables/agent/WI-20261219-ATS-019-evidence-pack.md and 020, scripts/validation/synthetic-full-restore/rehearse_b2_erasure.py and deliverables/agent/WI-20261220-ATS-010-evidence-pack.md and WI-20261220-ATS-011-evidence-pack.md
Files: frontend/src, src/main, src/salesCandidate, src/salesCandidateTest, src/test
Repro: Disposable local fixtures only. No existing database or backup access.
[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261220-ATS-012-summary.md in Korean
Agent-facing -> deliverables/agent/WI-20261220-ATS-012-evidence-pack.md via create-wi-evidence-pack
Handoff Packet -> deliverables/agent/WI-20261220-ATS-012-handoff.md
[TRACEABILITY REQUIREMENTS]
Record defects, evidence pointers, tests, limitations, rollback. Preserve other edits on main 2076274.


