[WI HEADER]
WI ID: WI-20261220-ATS-016
REQ: REQ-20261220-ATS-006
Agent: qa-integ
Session: none
Depends On: WI-20261220-ATS-015
Blocks: -
[WI SUMMARY]
Why: Sales recovery readiness after trial closure rehearsal.
Scope (in/out): Implement and run isolated local sales 62-table backup via actual restic, mysqldump, restore to separate temporary MySQL and restored media, run pinned sales JAR default hold, check login, license, media ranges, no rights changes, detect damaged backup. Own sales_candidate_loopback.py and sales_roundtrip*.py tests only.
DoD: Demonstrate success and refusal with tests. Report gaps and receipts.
Constraints/Forbidden: Local synthetic only. No production, existing DB, real backup, scheduler, provider, credentials, git history, new dependency or delegation.
[ACCEPTANCE CRITERIA]
Functional: Verify positive and negative cases without external effects.
Performance: Bounded and disposable.
Quality: Execute tests, preserve unrelated work and document limitations.
[INPUT POINTERS]
Tier 0: docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md, docs/standards/evidence-pack-standard.md
Tier 1: docs/policies/security-policy.md, docs/policies/quality-gates.md, docs/policies/access-control-policy.md
Tier 2: docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md
REQ/Context: deliverables/user/REQ-20261220-ATS-006.md, deliverables/user/WI-20261219-ATS-020-summary.md, deliverables/agent/WI-20261220-ATS-012-evidence-pack.md and 015.
Files: scripts/validation/synthetic-full-restore/windows_roundtrip.py, scripts/validation/sales_candidate_loopback.py
Repro: Windows Python -B, isolated fixtures only.
[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261220-ATS-016-summary.md in Korean
Agent-facing -> deliverables/agent/WI-20261220-ATS-016-evidence-pack.md via create-wi-evidence-pack
Handoff Packet -> deliverables/agent/WI-20261220-ATS-016-handoff.md
[TRACEABILITY REQUIREMENTS]
Include exact commands, results, limitations, rollback and verification date. Preserve shared main 2076274.
