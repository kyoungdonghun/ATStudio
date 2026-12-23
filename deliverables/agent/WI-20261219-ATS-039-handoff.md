[WI HEADER]
WI ID: WI-20261219-ATS-039
REQ: REQ-20261219-ATS-014
Agent: se
Depends On: WI-20261219-ATS-034, 035, 036
Blocks: -
[WI SUMMARY]
Why: Phase ⑤ local implementation per WI028 and WI030.
Scope (in/out): Entitlement correction, paid license periods after renewals and upgrades and refunds, lapse, reactivation and proof. Own entitlement correction, license/access, new period service and related SQL.
DoD: Coordinate contracts immediately, implement and run focused tests including failures. Preserve B2. No UI/notice redesign.
Constraints/Forbidden: No operational changes, external requests, actual credentials, git writes or further delegation. Preserve pending work and B2. Only synthetic isolated tests.
[ACCEPTANCE CRITERIA]
Functional: WI030 purchase and proof requirements. Retain monthly list price and default denials. No invented historical evidence.
Performance: No external load.
Quality: Negative and positive tests. Avoid sensitive data.
[INPUT POINTERS]
Tier 0: docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md
Tier 1: docs/policies/security-policy.md, docs/index.md
Tier 2: deliverables\user\REQ-20261219-ATS-014.md, deliverables/user/WI-20261219-ATS-030-summary.md and 027-036 including evidence packs, docs/design/, docs/ui/, src/, frontend/
[OUTPUT CONTRACT]
Use create-wi-evidence-pack for deliverables/agent/WI-20261219-ATS-039-evidence-pack.md. Korean summary deliverables/user/WI-20261219-ATS-039-summary.md.
[TRACEABILITY REQUIREMENTS]
Point to files, tests and limits. Local main 2076274 plus worktree.
