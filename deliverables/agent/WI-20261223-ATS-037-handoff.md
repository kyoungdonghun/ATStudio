[WI HEADER]
WI ID: WI-20261223-ATS-037
REQ: REQ-20261223-ATS-004
Agent: cr
Depends On: 033,034,035
Blocks: MA closeout after verification

[WI SUMMARY]
Why: Independent privacy and reconstruction validation
Scope and DoD: Review MA isolated clean candidate and Git diff for disclosure risks, forgotten sources, preservation of historical records, link correction semantics, ignore precision and operating boundaries. Independently exercise focused tests and report must-fix items to MA for remediation and retest. No operational calls, private environment or actual deployment.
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
- docs/registry/git-checkpoint-20261117.md, WI033 through WI035

[OUTPUT CONTRACT]
- deliverables/user/WI-20261223-ATS-037-summary.md
- deliverables/agent/WI-20261223-ATS-037-evidence-pack.md
- deliverables/agent/WI-20261223-ATS-037-handoff.md

[TRACEABILITY REQUIREMENTS]
Use create-wi-evidence-pack per .claude/config/context-injection-rules.json, include references, commands, tests, exclusions and rollback. Report any failed attempt.
