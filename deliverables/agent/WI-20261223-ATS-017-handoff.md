[WI HEADER]
WI ID: WI-20261223-ATS-017
REQ: REQ-20261223-ATS-001
Agent: qa
Depends On: 001,002,003,013
Blocks: Final assembly

[WI SUMMARY]
Why: Final candidate consistency, tracked dependencies and redacted review
Scope and DoD: Independently verify eligible source scope by reading paths and checking relevant dependencies and sensitive patterns. Preserve historical artifacts and unrelated files. No staging or Git writes. If candidate needs corrections send paths to MA. No private files. Only own outputs.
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
- Current handoffs, .gitattributes and sales sources and script references. Exclude historical unrelated work, customer material, uploads, temp evidence and private files.

[OUTPUT CONTRACT]
- deliverables/user/WI-20261223-ATS-017-summary.md
- deliverables/agent/WI-20261223-ATS-017-evidence-pack.md
- deliverables/agent/WI-20261223-ATS-017-handoff.md

[TRACEABILITY REQUIREMENTS]
Use create-wi-evidence-pack per .claude/config/context-injection-rules.json, include references, commands, tests, exclusions and rollback. Report any failed attempt.
