[WI HEADER]
WI ID: WI-20261225-ATS-003
REQ: REQ-20261225-ATS-001
Agent: qa-integ
Depends On: -
Blocks: 006
[WI SUMMARY]
Why: Complete available original 14-17 checks while billing setup is pending.
Scope and DoD: B. Verify latest sales integration under Linux nginx and isolated synthetic workloads, restart and rollback where feasible. Measure and document limits.
Constraints: No production changes, original delivery, external mail, new fees, payment, retention or calendar changes. MA coordinates isolated VPS access only. Preserve all unrelated changes.
[ACCEPTANCE CRITERIA]
Functional: Verify target identity and changed paths. Report evidence for every claimed result.
Performance: Bound workload, stop on operational contention. No parallel remote trials.
Quality: Check negative outcomes, disclose holds and distinguish fixtures from real executions.
[INPUT POINTERS]
Tier 0: docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md
Tier 1: docs/policies/security-policy.md, docs/policies/quality-gates.md
Tier 2: docs/current-operations.md, deliverables/user/REQ-20261225-ATS-001.md, deliverables/user/WI-20261223-ATS-069-summary.md, scripts/sales_isolation, scripts/validation, deploy/single-vps/runbooks/sales-readiness.md
[OUTPUT CONTRACT]
deliverables/agent/WI-20261225-ATS-003-evidence-pack.md and consolidated user summary under WI-20261225-ATS-006. Cite exact scope, commands, environment, status and remaining conditions.
[TRACEABILITY]
main 7ab758e plus declared working files. Report changes, stops, and cleanup. Do not commit or push.
