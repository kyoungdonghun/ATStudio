[WI HEADER]
WI ID: WI-20261223-ATS-063
REQ: REQ-20261223-ATS-010
Agent: qa-integ
Depends On: -
Blocks: 065

[WI SUMMARY]
Why: Independent review of first-sale workflows as specified in WI057 and WI061
Scope (in/out): 24 약관·개인정보 공지 게시, 광고와 분리, 발송 대상과 중복 대조. Review the product and test evidence, fix proven in-scope issues and retest.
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
- deliverables/user/REQ-20261223-ATS-010.md, REQ-20261220-ATS-031 and REQ-20261223-ATS-009 + WI057, WI058–061 evidence
- deliverables/user/WI-20261223-ATS-059-summary.md and deliverables/agent/WI-20261223-ATS-059-evidence-pack.md
- scripts/validation/sales_held_operations.psv and scripts/validation/held-notice, build/wi059/test-results/test

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261223-ATS-063-summary.md
Agent-facing -> deliverables/agent/WI-20261223-ATS-063-evidence-pack.md
Handoff Packet -> deliverables/agent/WI-20261223-ATS-063-handoff.md

[TRACEABILITY REQUIREMENTS]
Use create-wi-evidence-pack. Include sources, changes, command, results, limits and rollback.
