[WI HEADER]
WI ID: WI-20261223-ATS-038
REQ: REQ-20261223-ATS-005
Agent: se
Depends On: -
Blocks: 040 041

[WI SUMMARY]
Why: Identify obsolete generated build outputs
Scope and DoD: Create reviewed-candidate inventory only in build/cleanup1223/w38. No deletion. Find obsolete generated jar and package copies and fully reproducible caches/classes/intermediate artifacts, preserve current or referenced packages, hashes, live dependencies, old evidence and unfinished work. Send exact inventory and exclusions to cr.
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
- deliverables/user/REQ-20261223-ATS-005.md
- docs/registry/git-checkpoint-20261117.md and deliverables/user/WI-20261223-ATS-032-summary.md
- WI-20261213-ATS-125 to 127 and WI-20261223-ATS-032 to 037

[OUTPUT CONTRACT]
- deliverables/user/WI-20261223-ATS-038-summary.md
- deliverables/agent/WI-20261223-ATS-038-evidence-pack.md
- deliverables/agent/WI-20261223-ATS-038-handoff.md

[TRACEABILITY REQUIREMENTS]
Use create-wi-evidence-pack per .claude/config/context-injection-rules.json, include references, commands, tests, exclusions and rollback. Report any failed attempt.
