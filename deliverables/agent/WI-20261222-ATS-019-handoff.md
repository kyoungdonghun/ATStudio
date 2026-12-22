[WI HEADER]
WI ID: WI-20261222-ATS-019
REQ: REQ-20261222-ATS-007
Agent: re
Depends On: -
Blocks: -
[WI SUMMARY]
Why: E-6 independent review before signup.
Scope (in/out): Review trial/budget, verified checkout and PC alarm/receipt retries, policy consistency. Reproduce and fix gaps. Own scripts/nhn_mail/trial*.py, pc_candidate.py, test_pc_candidate.py, new related tests. Coordinate pack hashes with WI018. No browser integration concurrently, notify MA.
DoD: Review, bounded fixes, regression, evidence.
Constraints/Forbidden: Local synthetic only. No operational changes, real data, credentials, external calls, sends, payments, scheduling, prior evidence changes, git writes or further delegation.
[ACCEPTANCE CRITERIA]
Functional: Reproduce boundary failures and verify fixes and normal cases.
Performance: Bounded time and isolated local state.
Quality: Record commands, limits and integration dependencies.
[INPUT POINTERS]
Tier 0: docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md
Tier 1: docs/policies/security-policy.md, docs/policies/quality-gates.md
Tier 2: docs/index.md, deliverables/user/REQ-20261222-ATS-007.md, deliverables/user/WI-20261222-ATS-003-summary.md, deliverables/agent/WI-20261222-ATS-014-evidence-pack.md, deliverables/agent/WI-20261222-ATS-015-evidence-pack.md, deliverables/agent/WI-20261222-ATS-016-evidence-pack.md
Files: scripts/nhn_mail/package.md, scripts/nhn_mail/trial.py, scripts/nhn_mail/PC.md, scripts/nhn_mail/VPS.md
[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261222-ATS-019-summary.md
Agent-facing -> deliverables/agent/WI-20261222-ATS-019-evidence-pack.md
Handoff Packet -> deliverables/agent/WI-20261222-ATS-019-handoff.md
[TRACEABILITY REQUIREMENTS]
Use create-wi-evidence-pack including references, commands, findings, scope, rollback, remaining risks and tests.
