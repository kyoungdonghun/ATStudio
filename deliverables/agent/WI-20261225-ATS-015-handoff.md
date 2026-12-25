[WI HEADER]
WI ID: WI-20261225-ATS-015
REQ: REQ-20261225-ATS-004
Agent: qa-integ
Depends On: 013,014 for final validation
Blocks: none
[WI SUMMARY]
Why: Resolve the stage 15 launcher review before the client enrolls.
Scope and DoD: Integrate approval and disposition modules in pc_launcher.py, test_pc_launcher.py, PC-LAUNCHER.md. Run focused integration and consolidate. Local synthetic data only.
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
deliverables/agent/WI-20261225-ATS-015-evidence-pack.md and consolidated deliverables/user/WI-20261225-ATS-015-summary.md by qa-integ.
[TRACEABILITY REQUIREMENTS]
Commands, actual results, risks and rollback. No secrets or personal details.
