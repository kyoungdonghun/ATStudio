[WI HEADER]
WI ID: WI-20261223-ATS-025
REQ: REQ-20261223-ATS-003
Agent: re
Depends On: -
Blocks: Independent E review

[WI SUMMARY]
Why: Sales readiness before NHN signup
Scope and DoD: Develop and exercise independent isolated sales restore onto a second local MySQL instance with bounded fixture-only authorization for application startup after complete checks. Verify data and rights, rejection of mismatch and recovery/rollback. Own new scripts/validation/sales_replacement* and matching tests only. No changes to guards on production or shared scripts.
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
- WI-20261223-ATS-004,011,014; scripts/validation/sales_control_restore.py

[OUTPUT CONTRACT]
- deliverables/user/WI-20261223-ATS-025-summary.md
- deliverables/agent/WI-20261223-ATS-025-evidence-pack.md
- deliverables/agent/WI-20261223-ATS-025-handoff.md

[TRACEABILITY REQUIREMENTS]
Use create-wi-evidence-pack per .claude/config/context-injection-rules.json, include references, commands, tests, exclusions and rollback. Report any failed attempt.
