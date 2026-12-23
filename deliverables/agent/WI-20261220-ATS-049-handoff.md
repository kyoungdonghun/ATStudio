[WI HEADER]
WI ID: WI-20261220-ATS-049
REQ: REQ-20261220-ATS-016
Agent: sa
Depends On: WI-20261220-ATS-046
Blocks: -

[WI SUMMARY]
Why: Stage 12D decision after synthetic Linux checks
Scope (in/out): Compare B2 retirement, data migration, backup, monitoring, restoration, rollback, load and operational conditions to latest evidence. Integrate peer reports and MA checks into final user-facing 12D cutover verdict with ordered gates and owners.
DoD: Clear evidence of coverage, missing or unverified conditions and sequencing.
Constraints/Forbidden: Write only your summary and evidence. No remote access, private data, external actions, code edits, Git writes, delegation or changes to operations and schedules.

[ACCEPTANCE CRITERIA]
Functional: Distinguish local, B2, restricted TEST and real sales. Use evidence pointers.
Performance: Local inspection only.
Quality: Avoid false release claims and duplicated decisions.

[INPUT POINTERS]
Tier 0: docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md, docs/standards/frontend-standards.md
Tier 1: docs/policies/quality-gates.md, docs/policies/security-policy.md, docs/policies/access-control-policy.md, docs/policies/versioning-policy.md
Tier 2: docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md
REQ/Context: deliverables/user/REQ-20261220-ATS-016.md and WI-20261220-ATS-023 through 046 evidence
Files: scripts/sales_isolation, scripts/sales_migration, scripts/deployment, src, frontend, related records

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261220-ATS-049-summary.md in Korean
Agent-facing -> deliverables/agent/WI-20261220-ATS-049-evidence-pack.md in English using create-wi-evidence-pack
Handoff Packet -> deliverables/agent/WI-20261220-ATS-049-handoff.md

[TRACEABILITY REQUIREMENTS]
2026-12-20 KST Windows main 2076274 plus working files. Record commands, findings, checks and limits.
