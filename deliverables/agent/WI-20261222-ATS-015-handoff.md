[WI HEADER]
WI ID: WI-20261222-ATS-015
REQ: REQ-20261222-ATS-006
Agent: se
Depends On: D
Blocks: none
[WI SUMMARY]
Why: Prepare NHN before signup.
Scope: E3 VPS and PC monitor deployment artifacts, quota and integration under scripts/nhn_mail/package* and test_package*
DoD: Implement, test, record limitations.
Constraints/Forbidden: Synthetic, local only. No external requests, real credentials, payments, accounts, schedule or production access, Git writes, historical artifact changes or nested delegation.
[ACCEPTANCE CRITERIA]
Functional: Preserve existing constraints. Verify both success and holds.
Performance: bounded runs, isolated state
Quality: No real outbound delivery, preserve historical evidence.
[INPUT POINTERS]
Tier 0: docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md
Tier 1: docs/policies/security-policy.md, docs/policies/quality-gates.md
Tier 2: docs/index.md, deliverables/user/REQ-20261222-ATS-006.md, deliverables/user/WI-20261222-ATS-003-summary.md
Files: scripts/nhn_mail/README.md, scripts/nhn_mail/PC.md, scripts/nhn_mail/VPS.md
[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261222-ATS-015-summary.md
Agent-facing -> deliverables/agent/WI-20261222-ATS-015-evidence-pack.md
Handoff -> deliverables/agent/WI-20261222-ATS-015-handoff.md
[TRACEABILITY REQUIREMENTS]
Include paths, commands, results, limitations, rollback and approval boundaries.
