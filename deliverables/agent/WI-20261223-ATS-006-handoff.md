[WI HEADER]
WI ID: WI-20261223-ATS-006
REQ: REQ-20261223-ATS-001
Agent: se
Depends On: 002
Blocks: Area-specific remediation or independent verification

[WI SUMMARY]
Why: ⑭ sales signup terms and enforceable adult-only interim trial
Scope and DoD: Implement separate explicit adult confirmation in local sales-only registration incl journey, private PC and automated UI fixtures. Preserve B2 and ordinary registration. Strict server validation and UI clarity. No new proof or age data collection, never claim verification. No minors until decision. Add targeted tests. Keep reviewed pins unchanged for later independent review. Scope registration sources/tests only.
Constraints: Local only. No Git writes, production or external access, private inputs, provider calls, real data, schedule changes, live keys or unblocking commercial access. Preserve unrelated work.

[ACCEPTANCE CRITERIA]
Functional: Trace outcomes and follow-ups to concrete files or dated tests. Distinguish offline rehearsal from actual results.
Performance: Bounded local evidence, no real load.
Quality: Targeted checks for changes, clear limitations and rollback, anonymous outputs.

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
- docs/index.md#current-decision-entry
- .agents/skills/react-best-practices/AGENTS.md and docs/standards/frontend-standards.md where React applies
- deliverables/user/REQ-20261223-ATS-001.md
- deliverables/user/REQ-20261220-ATS-031.md and WI-20261220-ATS-121-summary.md
- deliverables/agent/WI-20261223-ATS-002-evidence-pack.md, salesRelease, frontend, scripts/validation/sales_pc, scripts/validation/sales_journey*

[OUTPUT CONTRACT]
- deliverables/user/WI-20261223-ATS-006-summary.md
- deliverables/agent/WI-20261223-ATS-006-evidence-pack.md
- deliverables/agent/WI-20261223-ATS-006-handoff.md

[TRACEABILITY REQUIREMENTS]
Use create-wi-evidence-pack per .claude/config/context-injection-rules.json, include references, commands, tests, exclusions and rollback. Report any failed attempt.
