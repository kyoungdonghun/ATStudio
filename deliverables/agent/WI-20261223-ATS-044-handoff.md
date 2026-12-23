[WI HEADER]
WI ID: WI-20261223-ATS-044
REQ: REQ-20261223-ATS-006
Agent: se
Depends On: -
Blocks: 048

[WI SUMMARY]
Why: B pre-enrollment sales readiness
Scope and DoD: Exercise real member and administrator screens through ordinary application traffic to an isolated synthetic database. Prove state and persistence, denied or duplicate cases, record boundaries per action. Focus on held transitions. Reuse existing tools. Fix proven local workflow faults within scope.
Constraints: Isolated local synthetic fixtures only. No external traffic, secrets, real records, production, payment, sending, Git writes, access changes, pilot or schedule changes. Respect shared work.

[ACCEPTANCE CRITERIA]
Functional: Verify claims with specific evidence and distinguish residual blockers.
Performance: Bounded local work and no operational load.
Quality: Retain failed observations, independently verify corrections and avoid private data.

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
- docs/index.md#current-decision-entry and docs/current-operations.md
- .agents/skills/react-best-practices/AGENTS.md and docs/standards/frontend-standards.md for React
- deliverables/user/REQ-20261223-ATS-006.md and REQ-20261220-ATS-031.md
- deliverables/user/WI-20261223-ATS-032-summary.md and WI024–031 evidence
- scripts/validation/sales_held_operations.psv, deploy/single-vps/runbooks/sales-readiness.md

[OUTPUT CONTRACT]
- deliverables/user/WI-20261223-ATS-044-summary.md
- deliverables/agent/WI-20261223-ATS-044-evidence-pack.md
- deliverables/agent/WI-20261223-ATS-044-handoff.md

[TRACEABILITY REQUIREMENTS]
Apply create-wi-evidence-pack and .claude/config/context-injection-rules.json. Record commands, ownership, limits, evidence and rollback.
