[WI HEADER]
WI ID: WI-20261223-ATS-003
REQ: REQ-20261223-ATS-001
Agent: re
Depends On: -
Blocks: Area-specific remediation or independent verification

[WI SUMMARY]
Why: ⑯ sale recovery, monitoring and performance readiness
Scope and DoD: Map current B2 and sale timers, restore and synthetic performance/restart coverage and inspect available offline tests and candidate dependencies. Identify practical offline checks and priority gaps. Documentation only.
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
- deliverables/user/WI-20261220-ATS-049-summary.md, WI-20261220-ATS-119-summary.md, scripts/validation/, deploy/

[OUTPUT CONTRACT]
- deliverables/user/WI-20261223-ATS-003-summary.md
- deliverables/agent/WI-20261223-ATS-003-evidence-pack.md
- deliverables/agent/WI-20261223-ATS-003-handoff.md

[TRACEABILITY REQUIREMENTS]
Use create-wi-evidence-pack per .claude/config/context-injection-rules.json, include references, commands, tests, exclusions and rollback. Report any failed attempt.
