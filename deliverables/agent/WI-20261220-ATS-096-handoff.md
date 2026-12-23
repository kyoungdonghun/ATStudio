[WI HEADER]
WI ID: WI-20261220-ATS-096
REQ: REQ-20261220-ATS-029
Agent: se
Depends On: -
Blocks: -

[WI SUMMARY]
Why: Follow increased prices through renewal settlement.
Scope (in/out): Candidate synthetic monthly and yearly renewal, retry and duplicate handling.
DoD: Confirm paid period, license, frozen monthly basis and pending notices. Correct discrepancies.
Constraints/Forbidden: No remote access, real data, scheduling changes, external transactions, mail or git writes.
[ACCEPTANCE CRITERIA]
Functional: Approved changes apply once, no unauthorized increase or duplicate effects.
Performance: Local fixtures only.
Quality: Offline Gradle focused tests and regression checks.
[INPUT POINTERS]

Tier 0: docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md, docs/standards/frontend-standards.md
Tier 1: docs/policies/quality-gates.md, docs/policies/security-policy.md, docs/policies/access-control-policy.md, docs/policies/versioning-policy.md
Tier 2: docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md
REQ/Context: deliverables/user/REQ-20261220-ATS-029.md and WI-20261220-ATS-057 through 095 evidence
Files: scripts/sales_isolation, scripts/sales_migration, scripts/deployment, src, frontend, related records

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261220-ATS-096-summary.md in Korean
Agent-facing -> deliverables/agent/WI-20261220-ATS-096-evidence-pack.md in English using create-wi-evidence-pack
Handoff Packet -> deliverables/agent/WI-20261220-ATS-096-handoff.md

[TRACEABILITY REQUIREMENTS]
2026-12-20 KST Windows main 2076274 plus working files. Record commands, findings, checks and limits.
