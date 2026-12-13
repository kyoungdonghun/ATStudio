[WI HEADER]
WI ID: WI-20261213-ATS-089
REQ: REQ-20261213-ATS-008
Agent: qa-integ
Depends On: 084,085,088
Blocks: -
Session: none

[WI SUMMARY]
Why: Local B2 compiled UI verification of corrected checkout flows
Scope (in/out): Only disposable build/WI-20261213-ATS-089 plus its own evidence and summary. Use project-style local automated browser fixture similar to scripts/validation/feature-trial/sales-browser-journey.cjs. Chromium Playwright fresh headless profile in isolated synthetic tests only, block all external requests, serve local B2 bundle and API-shaped fake fixtures, no real data. No live browser or existing profiles.
DoD: Verify actual rendered unsupported-card diagnostic, no raw text, no unsafe retry on invalid callback; mounted player CTA after confirmed success without reload at desktop and mobile widths using fake APIs and registered B2 route. Report test scope and any limitation precisely.
Constraints/Forbidden: MA only for remote access and runtime decisions. No live or private credentials, outside contact, Git writes, operational changes, original evidence edits or tests against real users. No further delegation. Preserve worktree and existing application artifacts.

[ACCEPTANCE CRITERIA]
Functional:
- [ ] Verify actual rendered unsupported-card diagnostic, no raw text, no unsafe retry on invalid callback; mounted player CTA after confirmed success without reload at desktop and mobile widths using fake APIs and registered B2 route. Report test scope and any limitation precisely.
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
deliverables/agent/WI-20261213-ATS-{084,085}-evidence-pack.md, frontend/src/{store/subscriptionInvalidation.ts,layouts/PlayerBar.tsx,pages/subscriber/SubscriptionPaymentPage.tsx,test/b2CheckoutPlayer.integration.test.tsx}, docs/ui/screen-flow.md, docs/design/index.md, frontend/package.json, deliverables/agent/WI-20261213-ATS-021-evidence-pack.md, build/WI-20261213-ATS-021/run.py
Repro/Logs: build/WI-20261213-ATS-089/ (local only); test and create-wi-evidence-pack per REQ.

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261213-ATS-089-summary.md (Korean summary, risks, approval points)
Agent-facing -> deliverables/agent/WI-20261213-ATS-089-evidence-pack.md (English evidence, reproducibility, provenance, tests, rollback)
Handoff Packet -> deliverables/agent/WI-20261213-ATS-089-handoff.md

[TRACEABILITY REQUIREMENTS]
Record evidence pointers, commands, outcomes, test bounds, rollback, current open conditions. No private identities or raw production material. Report findings to MA immediately.
