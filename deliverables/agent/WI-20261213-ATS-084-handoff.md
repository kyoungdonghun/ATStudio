[WI HEADER]
WI ID: WI-20261213-ATS-084
REQ: REQ-20261213-ATS-008
Agent: se
Depends On: 078
Blocks: -
Session: none

[WI SUMMARY]
Why: Resolve both B2 checkout findings locally
Scope (in/out): Frontend payment failure hint and player subscription refresh on confirmed success. Own source and component unit tests only, no new libraries. Preserve in-progress policy and B2 changes.
DoD: Reproduce before fix. Fixed Korean hint for NOT_SUPPORTED_CARD_TYPE without trusting URL message or advising another charge; maintain authoritative server wins. Revalidate player from current subscription API only for appropriate account after confirmed success, no reload. Check race and non-success. Run focused tests.
Constraints/Forbidden: MA only for remote access and runtime decisions. No live or private credentials, outside contact, Git writes, operational changes, original evidence edits or tests against real users. No further delegation. Preserve worktree and existing application artifacts.

[ACCEPTANCE CRITERIA]
Functional:
- [ ] Reproduce before fix. Fixed Korean hint for NOT_SUPPORTED_CARD_TYPE without trusting URL message or advising another charge; maintain authoritative server wins. Revalidate player from current subscription API only for appropriate account after confirmed success, no reload. Check race and non-success. Run focused tests.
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
deliverables/user/REQ-20261213-ATS-008.md, deliverables/user/REQ-20261213-ATS-{003,004,005}.md, deliverables/agent/WI-20261213-ATS-{029,032,033,038}-evidence-pack.md
frontend/src/{layouts/PlayerBar,pages/subscriber/SubscriptionPaymentPage,pages/subscriber/SubscriptionManagePage}.tsx, docs/ui/, docs/design/, frontend/package.json
Repro/Logs: build/WI-20261213-ATS-084/ (local only); test and create-wi-evidence-pack per REQ.

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261213-ATS-084-summary.md (Korean summary, risks, approval points)
Agent-facing -> deliverables/agent/WI-20261213-ATS-084-evidence-pack.md (English evidence, reproducibility, provenance, tests, rollback)
Handoff Packet -> deliverables/agent/WI-20261213-ATS-084-handoff.md

[TRACEABILITY REQUIREMENTS]
Record evidence pointers, commands, outcomes, test bounds, rollback, current open conditions. No private identities or raw production material. Report findings to MA immediately.
