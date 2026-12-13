[WI HEADER]
WI ID: WI-20261213-ATS-049
REQ: REQ-20261213-ATS-006
Agent: sa
Depends On: 042,044
Blocks: 047
Session: none

[WI SUMMARY]
Why: Complete the verified source-to-shadow DB copy and guard before the one-off pilot admission.
Scope (in/out): Work ONLY under scripts/deployment/b2_data_transition/new module and build/WI-20261213-ATS-049. Reuse WI044 rehearsal, WI040 guard. No altering original or existing WI/pins. Enforce source SQL metadata, row, time zone and next ID preservation (including differences after row removal). Controlled disposable MySQL only.
DoD: Produce isolated exact shadow-copy/check + verified five migration sequence callable for an operator with the source frozen. Verify auto_increment identities, B1 unchanged, terminal hold on failure, no unsafe replay. No production credential, source write, remote, customer data or deletes. Include reproducible synthetic verification and state explicit remaining target assumptions.
Constraints/Forbidden: MA only for remote access and runtime decisions. No live or private credentials, outside contact, Git writes, operational changes, original evidence edits or tests against real users. No further delegation. Preserve worktree and existing application artifacts.

[ACCEPTANCE CRITERIA]
Functional:
- [ ] Produce isolated exact shadow-copy/check + verified five migration sequence callable for an operator with the source frozen. Verify auto_increment identities, B1 unchanged, terminal hold on failure, no unsafe replay. No production credential, source write, remote, customer data or deletes. Include reproducible synthetic verification and state explicit remaining target assumptions.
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
WI040,042,044, prior isolated MySQL fixtures. Field observations 43 tables, 520 columns, zero hooks Linux MySQL 8.0.46 B1 matched trigger-free WI040 DDL, JVM Asia/Seoul and JDBC UTC.
Repro/Logs: build/WI-20261213-ATS-049/ (local only); test and create-wi-evidence-pack per REQ.

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261213-ATS-049-summary.md (Korean summary, risks, approval points)
Agent-facing -> deliverables/agent/WI-20261213-ATS-049-evidence-pack.md (English evidence, reproducibility, provenance, tests, rollback)
Handoff Packet -> deliverables/agent/WI-20261213-ATS-049-handoff.md

[TRACEABILITY REQUIREMENTS]
Record evidence pointers, commands, outcomes, test bounds, rollback, current open conditions. No private identities or raw production material. Report findings to MA immediately.
