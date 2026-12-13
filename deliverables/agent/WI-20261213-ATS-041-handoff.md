[WI HEADER]
WI ID: WI-20261213-ATS-041
REQ: REQ-20261213-ATS-006
Agent: qa-integ
Depends On: 038
Blocks: 042
Session: none

[WI SUMMARY]
Why: Reconcile the new WI029 runtime with existing VPS installation procedures.
Scope (in/out): Inspect local runtime contract, server release/config, mail relay, TEST billing, routing, stop and rollback steps. Implement narrowly scoped offline checks / deployment assembly needed using existing toolchain under scripts/deployment/b2_release_check only. No real keys.
DoD: Provide verifiable artifact and runtime requirements, enforce test-only, no bootstrap or production impact. Report blockers and output ready for MA.
Constraints/Forbidden: MA only for remote access and runtime decisions. No live or private credentials, outside contact, Git writes, operational changes, original evidence edits or tests against real users. No further delegation. Preserve worktree and existing application artifacts.

[ACCEPTANCE CRITERIA]
Functional:
- [ ] Provide verifiable artifact and runtime requirements, enforce test-only, no bootstrap or production impact. Report blockers and output ready for MA.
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
deploy/single-vps, scripts/deployment/b2*nginx.py, scripts/validation/vps-selling-web, scripts/deployment/backup/b2_cutover, deliverables/agent/WI-20261213-ATS-012-evidence-pack.md
Repro/Logs: build/WI-20261213-ATS-041/ (local only); test and create-wi-evidence-pack per REQ.

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261213-ATS-041-summary.md (Korean summary, risks, approval points)
Agent-facing -> deliverables/agent/WI-20261213-ATS-041-evidence-pack.md (English evidence, reproducibility, provenance, tests, rollback)
Handoff Packet -> deliverables/agent/WI-20261213-ATS-041-handoff.md

[TRACEABILITY REQUIREMENTS]
Record evidence pointers, commands, outcomes, test bounds, rollback, current open conditions. No private identities or raw production material. Report findings to MA immediately.
