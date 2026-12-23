[WI HEADER]
WI ID: WI-20261219-ATS-041
REQ: REQ-20261219-ATS-015
Agent: cr
Session: none
Depends On: WI-20261219-ATS-037, 038, 039
Blocks: -
[WI SUMMARY]
Why: Independent stage 5 review and corrections.
Scope (in/out): WI038 refund intake, calculation, claims, provider verification, concurrency and payment holds (SalesRefundPolicy), matching tests. Coordinate cross-file ownership. UI and mail deferred.
DoD: Inspect actual paths, report defects, correct with regression coverage. Track failures and limits.
Constraints/Forbidden: Local synthetic only. No operational, backup, real service, external request, credential, Git or unrelated edits. No delegation.
[ACCEPTANCE CRITERIA]
Functional: No post-term grace. D+3 retry only. Receipt-day monthly list deductions. Preserve proof and prevent duplicate effects.
Performance: No external load.
Quality: Negative and positive tests, independent from previous implementers.
[INPUT POINTERS]
Tier 0: docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md
Tier 1: docs/policies/security-policy.md, docs/policies/quality-gates.md, docs/index.md
Tier 2: deliverables/user/REQ-20261219-ATS-015.md, deliverables/agent/WI-20261219-ATS-030-evidence-pack.md and 037-039, docs/design/payment-refund-receipt-settlement-policy.md, src/main, src/salesCandidate, src/salesCandidateTest, src/test
[OUTPUT CONTRACT]
Use create-wi-evidence-pack for deliverables/agent/WI-20261219-ATS-041-evidence-pack.md and Korean summary deliverables/user/WI-20261219-ATS-041-summary.md.
[TRACEABILITY REQUIREMENTS]
Local main 2076274 plus worktree. Record defect paths, tests, results, rollback and exclusions.
