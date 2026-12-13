[WI HEADER]
WI ID: WI-20261213-ATS-091
REQ: REQ-20261213-ATS-009
Agent: qa-integ
Depends On: 090
Blocks: -
Session: none

[WI SUMMARY]
Why: Prepare report evidence for B2 step 7.
Scope (in/out): QA of screenshots supplied by MA, original JPEG ZIP, evidence and summary. No live access, Git operations, edits to images or unrelated files.
DoD: Validate files and ZIP, distinguish actual device and viewport checks.
Constraints/Forbidden: No independent browser access or external delivery.
[ACCEPTANCE CRITERIA]
Functional:
- [ ] Verify original assets including home, PC and mobile dimensions, privacy and status.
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
deliverables/user/REQ-20261213-ATS-009.md, deliverables/user/REQ-20261213-ATS-{003,004,005}.md, deliverables/agent/WI-20261213-ATS-{029,032,033,038}-evidence-pack.md
deliverables/agent/WI-20261213-ATS-{084,085}-evidence-pack.md, frontend/src/{store/subscriptionInvalidation.ts,layouts/PlayerBar.tsx,pages/subscriber/SubscriptionPaymentPage.tsx,test/b2CheckoutPlayer.integration.test.tsx}, docs/ui/screen-flow.md, docs/design/index.md, frontend/package.json, deliverables/agent/WI-20261213-ATS-021-evidence-pack.md, build/WI-20261213-ATS-021/run.py
Repro/Logs: build/WI-20261213-ATS-091/ (local only); test and create-wi-evidence-pack per REQ.

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261213-ATS-091-summary.md (Korean summary, risks, approval points)
Agent-facing -> deliverables/agent/WI-20261213-ATS-091-evidence-pack.md (English evidence, reproducibility, provenance, tests, rollback)
Handoff Packet -> deliverables/agent/WI-20261213-ATS-091-handoff.md

[TRACEABILITY REQUIREMENTS]
Record evidence pointers, commands, outcomes, test bounds, rollback, current open conditions. No private identities or raw production material. Report findings to MA immediately.

