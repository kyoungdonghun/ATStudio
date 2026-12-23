[WI HEADER]
WI ID: WI-20261223-ATS-036
REQ: REQ-20261223-ATS-004
Agent: qa
Depends On: 033,034,035
Blocks: MA closeout after verification

[WI SUMMARY]
Why: Clean source recovery
Scope and DoD: Verify the MA isolated clean Git copy locally. Confirm tracked-only backup continuation tests, admin mail source completeness, optional local validation tools, B2 packaging coverage and exclusions, offline builds in clone only. No live config, secrets, DB, host timers or external contact. Record commands and limits.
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
- deliverables/user/REQ-20261223-ATS-004.md
- docs/registry/git-checkpoint-20261117.md and deliverables/user/WI-20261223-ATS-032-summary.md
- scripts/reconstruction/README.md and WI033 to WI035

[OUTPUT CONTRACT]
- deliverables/user/WI-20261223-ATS-036-summary.md
- deliverables/agent/WI-20261223-ATS-036-evidence-pack.md
- deliverables/agent/WI-20261223-ATS-036-handoff.md

[TRACEABILITY REQUIREMENTS]
Use create-wi-evidence-pack per .claude/config/context-injection-rules.json, include references, commands, tests, exclusions and rollback. Report any failed attempt.
