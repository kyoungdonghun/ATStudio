[WI HEADER]
WI ID: WI-20261223-ATS-030
REQ: REQ-20261223-ATS-003
Agent: cr
Depends On: 025
Blocks: Integrated evidence

[WI SUMMARY]
Why: Independent verification of local sales readiness
Scope and DoD: E-B review: independently verify fixture-only replacement/recovery controls, failure handling and rollback integrity for WI025 and rerun. Fix and retest in sales_replacement* and related test paths only, coordinate port ownership.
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
- deliverables/agent/WI-20261223-ATS-025-evidence-pack.md, WI-20261223-ATS-018-summary.md

[OUTPUT CONTRACT]
- deliverables/user/WI-20261223-ATS-030-summary.md
- deliverables/agent/WI-20261223-ATS-030-evidence-pack.md
- deliverables/agent/WI-20261223-ATS-030-handoff.md

[TRACEABILITY REQUIREMENTS]
Use create-wi-evidence-pack per .claude/config/context-injection-rules.json, include references, commands, tests, exclusions and rollback. Report any failed attempt.
