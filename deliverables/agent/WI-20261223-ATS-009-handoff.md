[WI HEADER]
WI ID: WI-20261223-ATS-009
REQ: REQ-20261223-ATS-001
Agent: re
Depends On: 003
Blocks: Area-specific remediation or independent verification

[WI SUMMARY]
Why: ⑯ bounded sales candidate restart and mixed reads
Scope and DoD: Extend the current bounded real local pricing JAR exercise to concurrent plan, media range, member and admin checks, matched outcomes and safe stops across restart using only synthetic fixtures and runtime. Preserve source and historical pins, no permission expansion. Only scripts/validation/sales_read_restart.py and related tests.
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
- deliverables/agent/WI-20261223-ATS-003-evidence-pack.md, WI-20261220-ATS-135-evidence-pack.md, scripts/validation

[OUTPUT CONTRACT]
- deliverables/user/WI-20261223-ATS-009-summary.md
- deliverables/agent/WI-20261223-ATS-009-evidence-pack.md
- deliverables/agent/WI-20261223-ATS-009-handoff.md

[TRACEABILITY REQUIREMENTS]
Use create-wi-evidence-pack per .claude/config/context-injection-rules.json, include references, commands, tests, exclusions and rollback. Report any failed attempt.
