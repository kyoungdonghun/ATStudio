[WI HEADER]
WI ID: WI-20261213-ATS-070
REQ: REQ-20261213-ATS-006
Agent: sa
Depends On: 065,067
Blocks: 072
Session: none

[WI SUMMARY]
Why: Join DB and service and restored object in one controller
Scope (in/out): scripts/deployment/b2_cutover_host/cutover.py. Support operator invocation, no external actions.
DoD: Use WI065 and WI067 + 069 + 071. Execute single lock/fence/service stage/helper paths and migrations + ledger checks + capture + replay callback + activation or hold. Test ordering with no external effects.
Constraints/Forbidden: MA only for remote access and runtime decisions. No live or private credentials, outside contact, Git writes, operational changes, original evidence edits or tests against real users. No further delegation. Preserve worktree and existing application artifacts.

[ACCEPTANCE CRITERIA]
Functional:
- [ ] Use WI065 and WI067 + 069 + 071. Execute single lock/fence/service stage/helper paths and migrations + ledger checks + capture + replay callback + activation or hold. Test ordering with no external effects.
Performance:
- [ ] Bound tests to disposable local inputs. Retire owned temporary services.
Quality:
- [ ] Verify positive and fail-closed cases as applicable, identify unknowns, prove no unrelated changes and retain sanitized evidence.

[INPUT POINTERS]
Tier 0 (ordered)
docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md
Tier 1
docs/policies/security-policy.md, docs/policies/quality-gates.md, docs/policies/access-control-policy.md
Tier 2
AGENTS.md, .claude/config/context-injection-rules.json, docs/index.md, .agents/skills/react-best-practices/AGENTS.md, docs/adr/ADR-20261212-001-b2-trial-membership.md
deliverables/user/REQ-20261213-ATS-006.md, deliverables/user/REQ-20261213-ATS-{003,004,005}.md, deliverables/agent/WI-20261213-ATS-{029,032,033,038}-evidence-pack.md
WI065-067,069,071
Repro/Logs: build/WI-20261213-ATS-070/ (local only); test and create-wi-evidence-pack per REQ.

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261213-ATS-070-summary.md (Korean summary, risks, approval points)
Agent-facing -> deliverables/agent/WI-20261213-ATS-070-evidence-pack.md (English evidence, reproducibility, provenance, tests, rollback)
Handoff Packet -> deliverables/agent/WI-20261213-ATS-070-handoff.md

[TRACEABILITY REQUIREMENTS]
Record evidence pointers, commands, outcomes, test bounds, rollback, current open conditions. No private identities or raw production material. Report findings to MA immediately.
