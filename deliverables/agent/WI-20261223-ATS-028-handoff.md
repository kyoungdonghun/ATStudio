[WI HEADER]
WI ID: WI-20261223-ATS-028
REQ: REQ-20261223-ATS-003
Agent: cr
Depends On: 026
Blocks: Integrated evidence

[WI SUMMARY]
Why: Independent verification of local sales readiness
Scope and DoD: E-C review: independently verify bounded mixed load rehearsal, timing, byte accounting, projected cost and stop cases. Fix found issues in sales_load* and tests only. Coordinate port release with MA before any real loopback launch. No other load.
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
- deliverables/user/REQ-20261223-ATS-003.md
- deliverables/user/REQ-20261220-ATS-031.md and WI-20261220-ATS-121-summary.md
- deliverables/agent/WI-20261223-ATS-026-evidence-pack.md, WI-20261223-ATS-018-summary.md

[OUTPUT CONTRACT]
- deliverables/user/WI-20261223-ATS-028-summary.md
- deliverables/agent/WI-20261223-ATS-028-evidence-pack.md
- deliverables/agent/WI-20261223-ATS-028-handoff.md

[TRACEABILITY REQUIREMENTS]
Use create-wi-evidence-pack per .claude/config/context-injection-rules.json, include references, commands, tests, exclusions and rollback. Report any failed attempt.
