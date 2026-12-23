[WI HEADER]
WI ID: WI-20261223-ATS-013
REQ: REQ-20261223-ATS-001
Agent: qa-integ
Depends On: 005
Blocks: Area-specific remediation or independent verification

[WI SUMMARY]
Why: Historical 12c1 rehearsal vs changed source and deterministic checkouts
Scope and DoD: Reproduce legacy unreviewed project.py mismatch then restore exact historical reproduction using a clearly labeled frozen, verified 12c1 input from the original hash-verified local archive, NEVER mix this with current migrations. Keep mismatch detection and immutable historical ZIP and hashes. Change only scripts/sales_isolation/ plus .gitattributes to preserve exact sales-order-evidence.sql and sales-license-evidence.sql inputs in Git, plus necessary explicitly pinned route files if verified. Run regression and confirm original archive SHA.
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
- scripts/sales_isolation/pack.py, deliverables/agent/WI-20261220-ATS-046-evidence-pack.md, scripts/sales_migration/project.py (read-only), .gitattributes

[OUTPUT CONTRACT]
- deliverables/user/WI-20261223-ATS-013-summary.md
- deliverables/agent/WI-20261223-ATS-013-evidence-pack.md
- deliverables/agent/WI-20261223-ATS-013-handoff.md

[TRACEABILITY REQUIREMENTS]
Use create-wi-evidence-pack per .claude/config/context-injection-rules.json, include references, commands, tests, exclusions and rollback. Report any failed attempt.
