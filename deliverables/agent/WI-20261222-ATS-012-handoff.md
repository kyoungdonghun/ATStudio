[WI HEADER]
WI ID: WI-20261222-ATS-012
REQ: REQ-20261222-ATS-004
Agent: qa-integ
Depends On: Stage C
Blocks: none
[WI SUMMARY]
Why: Independent review of D candidate by a new reviewer. Reproduce, fix locally and retest.
Scope (in/out): Under scripts/nhn_mail/ only. pc*.py, test_pc*.py, PC.md. Review PC and TRIAL real workflow vs mocks, including old claims, crashes, protected outcomes, approval date boundaries and silent alert misses, minimal data, lookup recovery. Do not access actual settings. No edits to other modules.
DoD: Relevant regression tests and corrected local candidate. Communicate initial findings before implementing, no need to wait unless overlapping. No deployment or external trial.
Constraints/Forbidden: Only synthetic state. No network, private configuration, real secrets, users, billing, services, scheduled task access, Git writes or nested delegation. Do not rewrite prior evidence or binaries.
[ACCEPTANCE CRITERIA]
Functional: Resolve real gaps with focused offline tests, report unresolved cases. Preserve existing delivery policy, fail closed on ambiguity. No fallback or resubmission.
Performance: bounded IO and execution
Quality: verify current source against actual call sites, use mocked exchange only, no listener
[INPUT POINTERS]
Tier 0: docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md
Tier 1: docs/policies/security-policy.md, docs/policies/quality-gates.md, docs/policies/access-control-policy.md
Tier 2: docs/index.md, docs/templates/eval-report-template.md
REQ/Context Docs: deliverables/user/REQ-20261222-ATS-004.md, deliverables/user/WI-20261222-ATS-003-summary.md, deliverables/agent/WI-20261222-ATS-009-evidence-pack.md, scripts/nhn_mail/README.md
Files: scripts/nhn_mail/, deploy/single-vps/restricted-mail/relay.py, scripts/validation/sales_pc/pc_mail.py, scripts/deployment/b2_evening_live/pc_monitor.py
Repro/Logs: Offline only. B pinned distribution in build/WI-20261222-ATS-005/dist.
[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261222-ATS-012-summary.md
Agent-facing -> deliverables/agent/WI-20261222-ATS-012-evidence-pack.md
Handoff Packet -> deliverables/agent/WI-20261222-ATS-012-handoff.md
[TRACEABILITY REQUIREMENTS]
Evidence pointers, test commands and outcomes, limitations and rollback. Use create-wi-evidence-pack.
