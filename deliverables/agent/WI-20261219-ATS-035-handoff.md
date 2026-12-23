[WI HEADER]
WI ID: WI-20261219-ATS-035
REQ: REQ-20261219-ATS-013
Agent: pg
Depends On: WI-20261219-ATS-031, 032, 033
Blocks: -
[WI SUMMARY]
Scope (in/out): License and download backend, proof SQL, member/admin access, immutable rights/recording, identity across periods, tests. Check privacy, legacy, repeated delivery and blocked paths. Own license/download files only.
DoD: Independently review, reproduce material gaps, implement in-scope fixes, local focused regression. Coordinate shared contracts first.
Why: Independent review of phase ④ before stage ⑤.
Constraints/Forbidden: No operational changes, external requests, actual credentials, git writes or further delegation. Preserve pending work and B2. Only synthetic isolated tests.
[ACCEPTANCE CRITERIA]
Functional: WI030 purchase and proof requirements. Retain monthly list price and default denials. No invented historical evidence.
Performance: No external load.
Quality: Negative and positive tests. Avoid sensitive data.
[INPUT POINTERS]
Tier 0: docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md
Tier 1: docs/policies/security-policy.md, docs/index.md
Tier 2: deliverables\user\REQ-20261219-ATS-013.md, deliverables/user/WI-20261219-ATS-030-summary.md and 027-033 including evidence packs, docs/design/, docs/ui/, src/, frontend/
[OUTPUT CONTRACT]
Use create-wi-evidence-pack for deliverables/agent/WI-20261219-ATS-035-evidence-pack.md. Korean summary deliverables/user/WI-20261219-ATS-035-summary.md.
[TRACEABILITY REQUIREMENTS]
Point to files, tests and limits. Local main 2076274 plus worktree.
