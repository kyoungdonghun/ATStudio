[WI HEADER]
WI ID: WI-20261223-ATS-041
REQ: REQ-20261223-ATS-005
Agent: se
Depends On: 040 and MA verified digest before applying
Blocks: 042

[WI SUMMARY]
Why: Reclaim completed generated outputs
Scope and DoD: Prepare guarded one-time local cleanup. Apply only independently selected and MA confirmed WI040 manifest of build artifacts as-is, validate path ancestry, no links or hardlinks, exact size and digest, same workspace. Only file-level PowerShell deletion, no recursive or wildcard removal, no cross-shell deletion; audit protected files, record actual results. No cleanup of customer, source, runtime or evidence data.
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
- WI038 and WI040, prior WI-20261213-ATS-127 controls

[OUTPUT CONTRACT]
- deliverables/user/WI-20261223-ATS-041-summary.md
- deliverables/agent/WI-20261223-ATS-041-evidence-pack.md
- deliverables/agent/WI-20261223-ATS-041-handoff.md

[TRACEABILITY REQUIREMENTS]
Use create-wi-evidence-pack per .claude/config/context-injection-rules.json, include references, commands, tests, exclusions and rollback. Report any failed attempt.
