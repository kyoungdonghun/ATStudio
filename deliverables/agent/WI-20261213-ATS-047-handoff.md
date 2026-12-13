[WI HEADER]
WI ID: WI-20261213-ATS-047
REQ: REQ-20261213-ATS-006
Agent: cr
Depends On: 046
Blocks: -
Session: none

[WI SUMMARY]
Why: Independently verify the new B2 release and distinguish operational evidence from local evidence.
Scope (in/out): Read-only code and artifacts, synthetic local checks only. Verify release identity, message safety, trial guards, separate authorization/enrollment and recovery. Record only sanitized operational measurements supplied by MA.
DoD: Decide each gate with current evidence, retain failures, identify missing operational actions, and update REQ006 and its WI047 records. No private or production data in files.
Constraints/Forbidden: MA only for remote access and runtime decisions. No live or private credentials, outside contact, Git writes, operational changes, original evidence edits or tests against real users. No further delegation. Preserve worktree and existing application artifacts.

[ACCEPTANCE CRITERIA]
Functional:
- [ ] Decide each gate with current evidence, retain failures, identify missing operational actions, and update REQ006 and its WI047 records. No private or production data in files.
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
WI038-WI046 and MA field checks.
Repro/Logs: build/WI-20261213-ATS-047/ (local only); test and create-wi-evidence-pack per REQ.

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261213-ATS-047-summary.md (Korean summary, risks, approval points)
Agent-facing -> deliverables/agent/WI-20261213-ATS-047-evidence-pack.md (English evidence, reproducibility, provenance, tests, rollback)
Handoff Packet -> deliverables/agent/WI-20261213-ATS-047-handoff.md

[TRACEABILITY REQUIREMENTS]
Record evidence pointers, commands, outcomes, test bounds, rollback, current open conditions. No private identities or raw production material. Report findings to MA immediately.
