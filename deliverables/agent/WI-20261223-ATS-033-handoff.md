[WI HEADER]
WI ID: WI-20261223-ATS-033
REQ: REQ-20261223-ATS-004
Agent: pg
Depends On: -
Blocks: 036 037

[WI SUMMARY]
Why: Recover operational sources
Scope and DoD: Review all 7 b2_evening_live continue files, 6 deploy operator-mail files, host-hardening.md. Preserve live and local originals. Select safe sources, exercise offline tests, save any needed sanitized copies under build/ats040/overlay with original relative paths. Report exact selection and omissions, sensitive risks only in aggregate. No activation.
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
- WI-20261223-ATS-019 through 023, docs/policies/security-policy.md

[OUTPUT CONTRACT]
- deliverables/user/WI-20261223-ATS-033-summary.md
- deliverables/agent/WI-20261223-ATS-033-evidence-pack.md
- deliverables/agent/WI-20261223-ATS-033-handoff.md

[TRACEABILITY REQUIREMENTS]
Use create-wi-evidence-pack per .claude/config/context-injection-rules.json, include references, commands, tests, exclusions and rollback. Report any failed attempt.
