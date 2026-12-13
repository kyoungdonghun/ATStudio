# WI-20261212-ATS-002
REQ: REQ-20261212-ATS-001
Agent: se
Depends On: -
Blocks: 004
## WI summary
Audit B2 backend cutover, API by role, TEST isolation, grants, active catalog, registration, sender and release configuration. Implement essential bounded local backend safeguards with focused regression checks. Exclude unfinished 221 source from release without deleting user work.
## Acceptance criteria
- Confirm actual coverage with dated source and repeatable evidence. Distinguish local, mock, TEST and production.
- Preserve catalog, evidence links, unrelated files, roles, recovery and user data. No secrets, bulk mail, LIVE, data reset, 221 operation or new spending. Local tests use isolated data only.
- Bound checks to this scope, retain failures, report regressions, evidence and rollback.
## Input pointers
Tier 0 docs/standards/core-principles.md, docs/standards/documentation-standards.md, docs/standards/development-standards.md, docs/standards/glossary.md
Tier 1 docs/policies/security-policy.md, docs/policies/quality-gates.md
Tier 2 docs/index.md, deliverables/user/REQ-20261212-ATS-001.md, deliverables/user/REQ-20261104-ATS-002.md, src/main/java, scripts/deployment/toss_sales_preflight.py
## Output contract
deliverables/user/WI-20261212-ATS-002-summary.md and deliverables/agent/WI-20261212-ATS-002-evidence-pack.md with reproducible results and remaining gaps.
