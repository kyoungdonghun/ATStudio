[WI HEADER]
WI ID: WI-20261213-ATS-085
REQ: REQ-20261213-ATS-008
Agent: qa-fe
Depends On: 078
Blocks: -
Session: none

[WI SUMMARY]
Why: Exercise real checkout to mounted player interaction
Scope (in/out): New single frontend/src/test/b2CheckoutPlayer.integration.test.tsx only + own deliverables. Synthetic API fixtures. Coordinate integration interface with 084. No independent review.
DoD: Prove mounted player refresh on actual successful callback without reload and no false grant from fail redirect, simulate no real orders. Run focused integration regression.
Constraints/Forbidden: MA only for remote access and runtime decisions. No live or private credentials, outside contact, Git writes, operational changes, original evidence edits or tests against real users. No further delegation. Preserve worktree and existing application artifacts.

[ACCEPTANCE CRITERIA]
Functional:
- [ ] Prove mounted player refresh on actual successful callback without reload and no false grant from fail redirect, simulate no real orders. Run focused integration regression.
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
Repro/Logs: build/WI-20261213-ATS-085/ (local only); test and create-wi-evidence-pack per REQ.

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261213-ATS-085-summary.md (Korean summary, risks, approval points)
Agent-facing -> deliverables/agent/WI-20261213-ATS-085-evidence-pack.md (English evidence, reproducibility, provenance, tests, rollback)
Handoff Packet -> deliverables/agent/WI-20261213-ATS-085-handoff.md

[TRACEABILITY REQUIREMENTS]
Record evidence pointers, commands, outcomes, test bounds, rollback, current open conditions. No private identities or raw production material. Report findings to MA immediately.
