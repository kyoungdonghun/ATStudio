# WI-20261212-ATS-001
REQ: REQ-20261212-ATS-001
Agent: qa
Depends On: -
Blocks: 004
## WI summary
Verify all seven signed daily receipts against PC and server using WI-20261207-ATS-001. Check whether backup/monitoring continues, and determine if there is an SSH-only gap. Read-only.
## Acceptance criteria
- Confirm actual coverage with dated source and repeatable evidence. Distinguish local, mock, TEST and production.
- Preserve catalog, evidence links, unrelated files, roles, recovery and user data. No secrets, bulk mail, LIVE, data reset, 221 operation or new spending. Local tests use isolated data only.
- Bound checks to this scope, retain failures, report regressions, evidence and rollback.
## Input pointers
Tier 0 docs/standards/core-principles.md, docs/standards/documentation-standards.md, docs/standards/development-standards.md, docs/standards/glossary.md
Tier 1 docs/policies/security-policy.md, docs/policies/quality-gates.md
Tier 2 docs/index.md, deliverables/user/REQ-20261212-ATS-001.md, deliverables/user/REQ-20261104-ATS-002.md, scripts/deployment/backup/daily_windows.py
## Output contract
deliverables/user/WI-20261212-ATS-001-summary.md and deliverables/agent/WI-20261212-ATS-001-evidence-pack.md with reproducible results and remaining gaps.
