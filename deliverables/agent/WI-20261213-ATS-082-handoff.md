[WI HEADER]
WI ID: WI-20261213-ATS-082
REQ: REQ-20261213-ATS-007
Agent: cr
Depends On: 079,080,081,083
Blocks: -
Session: none

[WI SUMMARY]
Why: Independent review of completed local portions and cross-layer rehearsal before live installation
Scope (in/out): Review the ready cleanup, PC monitor, route and server deployment scripts and wire protocol. Synthetic tests in build/WI-20261213-ATS-082 only, no deployment or secret access. Report findings promptly.
DoD: Test or inspect missing, rollback, scope, dates, installer safety, storage rehydration guard and transport. Follow revisions through closure and annotate live boundary.
Constraints/Forbidden: MA only for remote access and runtime decisions. No live or private credentials, outside contact, Git writes, operational changes, original evidence edits or tests against real users. No further delegation. Preserve worktree and existing application artifacts.

[ACCEPTANCE CRITERIA]
Functional:
- [ ] Test or inspect missing, rollback, scope, dates, installer safety, storage rehydration guard and transport. Follow revisions through closure and annotate live boundary.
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
deliverables/agent/WI-20261213-ATS-078-field-addendum.md, deliverables/user/REQ-20261213-ATS-006.md, scripts/deployment/{backup/b2_evening,backup/b2_link,b2_history,b2_initial,b2_cutover_host}, scripts/deployment/b2_evening_live, deliverables/agent/WI-20261213-ATS-079-evidence-pack.md
Repro/Logs: build/WI-20261213-ATS-082/ (local only); test and create-wi-evidence-pack per REQ.

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261213-ATS-082-summary.md (Korean summary, risks, approval points)
Agent-facing -> deliverables/agent/WI-20261213-ATS-082-evidence-pack.md (English evidence, reproducibility, provenance, tests, rollback)
Handoff Packet -> deliverables/agent/WI-20261213-ATS-082-handoff.md

[TRACEABILITY REQUIREMENTS]
Record evidence pointers, commands, outcomes, test bounds, rollback, current open conditions. No private identities or raw production material. Report findings to MA immediately.
