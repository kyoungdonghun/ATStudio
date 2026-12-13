[WI HEADER]
WI ID: WI-20261213-ATS-044
REQ: REQ-20261213-ATS-006
Agent: se
Depends On: 039
Blocks: 046
Session: none

[WI SUMMARY]
Why: Enforce no collection of optional company phone on B2.
Scope (in/out): Only Java B2 related input paths (including update) and unit coverage. Do not alter non-trial flows. No change to versions, jars in WI directories or pins.
DoD: B2 must not save supplied optional company phone on creation or update. Keep existing data and mandatory contacts. Exercise crafted input, omission and regular mode. Focused Gradle tests, compile, determine candidate delta.
Constraints/Forbidden: MA only for remote access and runtime decisions. No live or private credentials, outside contact, Git writes, operational changes, original evidence edits or tests against real users. No further delegation. Preserve worktree and existing application artifacts.

[ACCEPTANCE CRITERIA]
Decision addendum, 2026-12-13. The operator also prohibited advertising sends. Block B2 marketing campaign creation, publication and dispatch including pending rows. Keep preferences, other notices, non-B2 behavior and existing data. Test both modes.
Functional:
- [ ] B2 must not save supplied optional company phone on creation or update. Keep existing data and mandatory contacts. Exercise crafted input, omission and regular mode. Focused Gradle tests, compile, determine candidate delta.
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
UserService and registration / update flow, WI039.
Repro/Logs: build/WI-20261213-ATS-044/ (local only); test and create-wi-evidence-pack per REQ.

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261213-ATS-044-summary.md (Korean summary, risks, approval points)
Agent-facing -> deliverables/agent/WI-20261213-ATS-044-evidence-pack.md (English evidence, reproducibility, provenance, tests, rollback)
Handoff Packet -> deliverables/agent/WI-20261213-ATS-044-handoff.md

[TRACEABILITY REQUIREMENTS]
Record evidence pointers, commands, outcomes, test bounds, rollback, current open conditions. No private identities or raw production material. Report findings to MA immediately.
