[WI HEADER]
WI ID: WI-20261223-ATS-046
REQ: REQ-20261223-ATS-006
Agent: qa
Depends On: -
Blocks: 049

[WI SUMMARY]
Why: D pre-enrollment sales readiness
Scope and DoD: Run a bounded sustained local mixed load with isolated synthetic fixtures and observed restart or recovery. Measure throughput, tail latency, bytes, failures and recovery, improve harness if needed. No online test.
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
- deliverables/user/WI-20261223-ATS-046-summary.md
- deliverables/agent/WI-20261223-ATS-046-evidence-pack.md
- deliverables/agent/WI-20261223-ATS-046-handoff.md

[TRACEABILITY REQUIREMENTS]
Apply create-wi-evidence-pack and .claude/config/context-injection-rules.json. Record commands, ownership, limits, evidence and rollback.
