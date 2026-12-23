[WI HEADER]
WI ID: WI-20261223-ATS-059
REQ: REQ-20261223-ATS-009
Agent: se
Depends On: -
Blocks: 061

[WI SUMMARY]
Why: Local implementation and focused testing of first-sale requirements
Scope (in/out): 24 약관·개인정보 공지 게시, 광고와 분리, 발송 대상과 중복 대조. Reuse existing ordinary UI, Spring, local H2, Chrome and simulated providers. Preserve both sales test modes and their holds, verify results against WI057.
DoD: Reconcile source, evidence, expected behavior and unverified dependencies.
Constraints/Forbidden: Local synthetic only. No outside traffic, live systems, real payment, mail, git writes, new permissions, changes to pilot, download controls or schedules.

[ACCEPTANCE CRITERIA]
Functional: Reconcile UI, effects, permitted actors and operating prerequisites.
Performance: No external load. Serialize Gradle browser trials using the WI051 mutex.
Quality: Reproducible evidence, preserve historical failures, no private logs.

[INPUT POINTERS]
Tier 0
- docs/standards/core-principles.md
- docs/standards/development-standards.md
- docs/standards/documentation-standards.md
- docs/standards/glossary.md
Tier 1
- docs/policies/security-policy.md
- docs/policies/quality-gates.md
- docs/architecture/system-design.md
Tier 2
- docs/index.md#current-decision-entry and docs/current-operations.md
- .agents/skills/react-best-practices/AGENTS.md and docs/standards/frontend-standards.md for React
- deliverables/user/REQ-20261223-ATS-009.md, REQ-20261220-ATS-031 and REQ-20261223-ATS-008 + WI057 and WI051–056 evidence
- deliverables/user/WI-20261223-ATS-056-summary.md and deliverables/agent/WI-20261223-ATS-056-evidence-pack.md
- scripts/validation/sales_held_operations.psv and scripts/validation/held-notice, build/wi056/test-results/test

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261223-ATS-059-summary.md
Agent-facing -> deliverables/agent/WI-20261223-ATS-059-evidence-pack.md
Handoff Packet -> deliverables/agent/WI-20261223-ATS-059-handoff.md

[TRACEABILITY REQUIREMENTS]
Use create-wi-evidence-pack. Include sources, changes, command, results, limits and rollback.
