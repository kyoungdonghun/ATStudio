[WI HEADER]
WI ID: WI-20261225-ATS-014
REQ: REQ-20261225-ATS-004
Agent: pg
Depends On: none
Blocks: 015
[WI SUMMARY]
Why: Resolve the stage 15 launcher review before the client enrolls.
Scope and DoD: Implement separately confirmed matched trial disposition in pc_disposition.py and test_pc_disposition.py. Preserve nonretry and budget. Local synthetic data only.
Constraints: Synthetic local data only. No provider or production calls, private inputs, changes to earlier approvals, Git writes, backup changes or new costs. Keep external entry closed.
[ACCEPTANCE CRITERIA]
Functional: Bind evidence to the correct code, preserve the one adult, one KRW 9900 TEST, two messages boundary.
Performance: Bounded local checks. Serialize fixed-port trials.
Quality: Separate rehearsals from external evidence and do not retry uncertain effects.
[INPUT POINTERS]
Tier 0: docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md
Tier 1: docs/policies/security-policy.md, docs/policies/quality-gates.md
Tier 2: docs/current-operations.md, deliverables/user/REQ-20261225-ATS-004.md, deliverables/agent/WI-20261225-ATS-008-evidence-pack.md, scripts/nhn_mail/PC-LAUNCHER.md, scripts/nhn_mail/pc_launcher.py, scripts/validation/sales_pc
[OUTPUT CONTRACT]
deliverables/agent/WI-20261225-ATS-014-evidence-pack.md and consolidated deliverables/user/WI-20261225-ATS-015-summary.md by qa-integ.
[TRACEABILITY REQUIREMENTS]
Commands, actual results, risks and rollback. No secrets or personal details.
