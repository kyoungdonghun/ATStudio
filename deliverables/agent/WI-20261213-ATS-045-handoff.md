[WI HEADER]
WI ID: WI-20261213-ATS-045
REQ: REQ-20261213-ATS-006
Agent: qa-fe
Depends On: 039
Blocks: 046
Session: none

[WI SUMMARY]
Why: Surface official B2 privacy information and remove unconsented company phone input.
Scope (in/out): Only frontend sources/tests. B2-only. Remove optional company phone at signup and changes, keep non-B2 unaffected. Provide accessible public privacy and business disclosure via anchored static path agreed with MA in signup and persistent public footer.
DoD: PC/mobile and accessible placement, no draft or hardcoded PII. Tests for visibility, omitted/null network field and unaffected nontrial. typecheck/eslint/prettier and isolated Vite B2 build.
Constraints/Forbidden: MA only for remote access and runtime decisions. No live or private credentials, outside contact, Git writes, operational changes, original evidence edits or tests against real users. No further delegation. Preserve worktree and existing application artifacts.

[ACCEPTANCE CRITERIA]
Decision addendum, 2026-12-13. B2 admin advertising sends are disabled. Match backend rejection in the campaign UI and preserve the non-advertising paths, opt-in and non-B2 behavior.
Functional:
- [ ] PC/mobile and accessible placement, no draft or hardcoded PII. Tests for visibility, omitted/null network field and unaffected nontrial. typecheck/eslint/prettier and isolated Vite B2 build.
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
WI039, docs/ui, docs/design, .agents/skills/{react-best-practices,typecheck,eslint,prettier}/SKILL.md.
Repro/Logs: build/WI-20261213-ATS-045/ (local only); test and create-wi-evidence-pack per REQ.

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261213-ATS-045-summary.md (Korean summary, risks, approval points)
Agent-facing -> deliverables/agent/WI-20261213-ATS-045-evidence-pack.md (English evidence, reproducibility, provenance, tests, rollback)
Handoff Packet -> deliverables/agent/WI-20261213-ATS-045-handoff.md

[TRACEABILITY REQUIREMENTS]
Record evidence pointers, commands, outcomes, test bounds, rollback, current open conditions. No private identities or raw production material. Report findings to MA immediately.
