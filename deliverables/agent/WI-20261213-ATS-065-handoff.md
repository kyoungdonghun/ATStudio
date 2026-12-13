[WI HEADER]
WI ID: WI-20261213-ATS-065
REQ: REQ-20261213-ATS-006
Agent: sa
Depends On: 064
Blocks: 068
Session: none

[WI SUMMARY]
Why: Run the actual Linux transition on an exclusively held source and preserve every DB identity.
Scope (in/out): Implement tested callable Linux provisioning and transition owner scripts/deployment/b2_cutover_host/database.py on top of WI057/060/063: prepare 3 isolated MySQL services, intermediate, B2, replay. Capture, enrollment, replay phases. Provide actual root service unit render, port and path contract, bounded data read, secure auth, validate synthetic. No remote.
DoD: Working operator module, bounded MySQL commands, durable claims and authority/fence callback guards, unit and export contract, synthetic verification.
Constraints/Forbidden: MA only for remote access and runtime decisions. No live or private credentials, outside contact, Git writes, operational changes, original evidence edits or tests against real users. No further delegation. Preserve worktree and existing application artifacts.

[ACCEPTANCE CRITERIA]
Functional:
- [ ] Working operator module, bounded MySQL commands, durable claims and authority/fence callback guards, unit and export contract, synthetic verification.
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
scripts/deployment/b2_initial_db/operator/, b2_data_transition/, WI056, WI063, WI064
Repro/Logs: build/WI-20261213-ATS-065/ (local only); test and create-wi-evidence-pack per REQ.

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261213-ATS-065-summary.md (Korean summary, risks, approval points)
Agent-facing -> deliverables/agent/WI-20261213-ATS-065-evidence-pack.md (English evidence, reproducibility, provenance, tests, rollback)
Handoff Packet -> deliverables/agent/WI-20261213-ATS-065-handoff.md

[TRACEABILITY REQUIREMENTS]
Record evidence pointers, commands, outcomes, test bounds, rollback, current open conditions. No private identities or raw production material. Report findings to MA immediately.
