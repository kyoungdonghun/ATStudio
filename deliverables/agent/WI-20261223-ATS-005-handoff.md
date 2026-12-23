[WI HEADER]
WI ID: WI-20261223-ATS-005
REQ: REQ-20261223-ATS-001
Agent: se
Depends On: 002
Blocks: Area-specific remediation or independent verification

[WI SUMMARY]
Why: ⑰ ensure reconciliation precedes trial erasure
Scope and DoD: Implement local migration pre-closure reconciliation and reject unresolved/incomplete/malformed records before deleting. Validate all noncopy tables and no residual identities. Include valid and invalid synthetic MySQL cases, negative tests must show unchanged source, ledger, target. Only scripts/sales_migration and associated new tests. No changes to B2 behavior.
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
- deliverables/agent/WI-20261223-ATS-002-evidence-pack.md, scripts/sales_migration/

[OUTPUT CONTRACT]
- deliverables/user/WI-20261223-ATS-005-summary.md
- deliverables/agent/WI-20261223-ATS-005-evidence-pack.md
- deliverables/agent/WI-20261223-ATS-005-handoff.md

[TRACEABILITY REQUIREMENTS]
Use create-wi-evidence-pack per .claude/config/context-injection-rules.json, include references, commands, tests, exclusions and rollback. Report any failed attempt.
