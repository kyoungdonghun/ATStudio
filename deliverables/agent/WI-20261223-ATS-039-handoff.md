[WI HEADER]
WI ID: WI-20261223-ATS-039
REQ: REQ-20261223-ATS-005
Agent: docops
Depends On: -
Blocks: 042

[WI SUMMARY]
Why: Clarify authoritative operating status and archive navigation
Scope and DoD: Update README and docs/index.md entry and add concise living operating guide distinguishing dated superseded decisions. Preserve working index private material, use clean HEAD-based separate version for publication. Verify links.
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
- docs/registry/git-checkpoint-20261223.md and WI032,037

[OUTPUT CONTRACT]
- deliverables/user/WI-20261223-ATS-039-summary.md
- deliverables/agent/WI-20261223-ATS-039-evidence-pack.md
- deliverables/agent/WI-20261223-ATS-039-handoff.md

[TRACEABILITY REQUIREMENTS]
Use create-wi-evidence-pack per .claude/config/context-injection-rules.json, include references, commands, tests, exclusions and rollback. Report any failed attempt.
