[WI HEADER]
WI ID: WI-20261213-ATS-039
REQ: REQ-20261213-ATS-006
Agent: pg
Depends On: 038
Blocks: 042
Session: none

[WI SUMMARY]
Why: Check final B2 TEST content and binding.
Scope (in/out): Audit the two source policies, prior user decisions, existing drafts and consent configuration, checkout and actual trial user journey. Prepare or correct narrowly scoped local policy materials and runnable content binding using external contact injection only as needed. No publishing.
DoD: Map wording and exact versions, avoid fake data or unconfirmed terms, verify actual server-to-screen agreement, distinguish missing decisions.
Constraints/Forbidden: MA only for remote access and runtime decisions. No live or private credentials, outside contact, Git writes, operational changes, original evidence edits or tests against real users. No further delegation. Preserve worktree and existing application artifacts.

[ACCEPTANCE CRITERIA]
Functional:
- [ ] Map wording and exact versions, avoid fake data or unconfirmed terms, verify actual server-to-screen agreement, distinguish missing decisions.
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
deliverables/user/REQ-20261212-ATS-001.md, deliverables/agent/WI-20261212-ATS-{008,009,010}-evidence-pack.md, docs/ui, docs/design, src/main, frontend/src, scripts/validation
Repro/Logs: build/WI-20261213-ATS-039/ (local only); test and create-wi-evidence-pack per REQ.

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261213-ATS-039-summary.md (Korean summary, risks, approval points)
Agent-facing -> deliverables/agent/WI-20261213-ATS-039-evidence-pack.md (English evidence, reproducibility, provenance, tests, rollback)
Handoff Packet -> deliverables/agent/WI-20261213-ATS-039-handoff.md

[TRACEABILITY REQUIREMENTS]
Record evidence pointers, commands, outcomes, test bounds, rollback, current open conditions. No private identities or raw production material. Report findings to MA immediately.
