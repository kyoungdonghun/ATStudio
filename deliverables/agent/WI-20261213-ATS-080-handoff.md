[WI HEADER]
WI ID: WI-20261213-ATS-080
REQ: REQ-20261213-ATS-007
Agent: sa
Depends On: 078
Blocks: 082
Session: none

[WI SUMMARY]
Why: Deployable B2 daily VPS worker and schedule
Scope (in/out): Own scripts/deployment/b2_evening_live/server*.py, reuse approved local B2 worker as feasible, reconcile actual new WI070 and history with safe consistent capture, separate namespace, bounded 7 KST dates 23:00, no deletion. Provide installation API and tests. No actual access.
DoD: Confirm source, retention, no stale ledger, reliable restore, bounded and signed final result; rapidly report adaptation strategy and needed handoffs
Constraints/Forbidden: MA only for remote access and runtime decisions. No live or private credentials, outside contact, Git writes, operational changes, original evidence edits or tests against real users. No further delegation. Preserve worktree and existing application artifacts.

[ACCEPTANCE CRITERIA]
Functional:
- [ ] Confirm source, retention, no stale ledger, reliable restore, bounded and signed final result; rapidly report adaptation strategy and needed handoffs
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
deliverables/user/REQ-20261213-ATS-007.md, deliverables/user/REQ-20261213-ATS-{003,004,005}.md, deliverables/agent/WI-20261213-ATS-{029,032,033,038}-evidence-pack.md
deliverables/agent/WI-20261213-ATS-078-field-addendum.md, deliverables/user/REQ-20261213-ATS-006.md, scripts/deployment/{backup/b2_evening,backup/b2_link,b2_history,b2_initial,b2_cutover_host}
Repro/Logs: build/WI-20261213-ATS-080/ (local only); test and create-wi-evidence-pack per REQ.

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261213-ATS-080-summary.md (Korean summary, risks, approval points)
Agent-facing -> deliverables/agent/WI-20261213-ATS-080-evidence-pack.md (English evidence, reproducibility, provenance, tests, rollback)
Handoff Packet -> deliverables/agent/WI-20261213-ATS-080-handoff.md

[TRACEABILITY REQUIREMENTS]
Record evidence pointers, commands, outcomes, test bounds, rollback, current open conditions. No private identities or raw production material. Report findings to MA immediately.
