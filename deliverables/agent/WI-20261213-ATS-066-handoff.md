[WI HEADER]
WI ID: WI-20261213-ATS-066
REQ: REQ-20261213-ATS-006
Agent: pg
Depends On: 064
Blocks: 068
Session: none

[WI SUMMARY]
Why: Bind encrypted initial object publication, ledger and PC checks to the same source.
Scope (in/out): Implement callable operator adapter under scripts/deployment/b2_cutover_host/point_owner*.py for WI058/059/062. Freshness under full fence, paired RPC limited to protected checksums, sealed full pending receipt in separate sibling path before first write, independent comparison, readback for WI060 replay, OPEN before exposure. No remote.
DoD: Exercise composition and failure using synthetic inputs, deliver concise invocation and data contract for MA. No secrets on wire.
Constraints/Forbidden: MA only for remote access and runtime decisions. No live or private credentials, outside contact, Git writes, operational changes, original evidence edits or tests against real users. No further delegation. Preserve worktree and existing application artifacts.

[ACCEPTANCE CRITERIA]
Functional:
- [ ] Exercise composition and failure using synthetic inputs, deliver concise invocation and data contract for MA. No secrets on wire.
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
scripts/deployment/b2_initial/, b2_history/, WI061+062+064
Repro/Logs: build/WI-20261213-ATS-066/ (local only); test and create-wi-evidence-pack per REQ.

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261213-ATS-066-summary.md (Korean summary, risks, approval points)
Agent-facing -> deliverables/agent/WI-20261213-ATS-066-evidence-pack.md (English evidence, reproducibility, provenance, tests, rollback)
Handoff Packet -> deliverables/agent/WI-20261213-ATS-066-handoff.md

[TRACEABILITY REQUIREMENTS]
Record evidence pointers, commands, outcomes, test bounds, rollback, current open conditions. No private identities or raw production material. Report findings to MA immediately.
