[WI HEADER]
WI ID: WI-20261219-ATS-032
REQ: REQ-20261219-ATS-012
Agent: qa-fe
Depends On: WI-20261219-ATS-030
Blocks: -
[WI SUMMARY]
Why: Phase ④ local implementation per approved REQ.
Scope (in/out): Frontend checkout consent, server quote display and recording before card auth, tests. Own frontend only. Coordinate with order31.
DoD: Working integrated code with focused local tests.
Constraints/Forbidden: No operational changes, external requests, actual credentials, git writes or further delegation. Preserve pending work and B2. Only synthetic isolated tests.
[ACCEPTANCE CRITERIA]
Functional: WI030 purchase and proof requirements. Retain monthly list price and default denials. No invented historical evidence.
Performance: No external load.
Quality: Negative and positive tests. Avoid sensitive data.
[INPUT POINTERS]
Tier 0: docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md
Tier 1: docs/policies/security-policy.md, docs/index.md
Tier 2: deliverables\user\REQ-20261219-ATS-012.md, deliverables/user/WI-20261219-ATS-030-summary.md and 027-029, docs/design/, docs/ui/, src/, frontend/
[OUTPUT CONTRACT]
Use create-wi-evidence-pack for deliverables/agent/WI-20261219-ATS-032-evidence-pack.md. Korean summary deliverables/user/WI-20261219-ATS-032-summary.md.
[TRACEABILITY REQUIREMENTS]
Point to files, tests and limits. Local main 2076274 plus worktree.
