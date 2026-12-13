[WI HEADER]
WI ID: WI-20261213-ATS-058
REQ: REQ-20261213-ATS-006
Agent: sa
Depends On: 054
Blocks: 061
Session: none

[WI SUMMARY]
Why: Store and restore the first B2 point without mutating prior restic inventory.
Scope (in/out): Implement a usable bounded encrypted archive via installed restic under scripts/deployment/b2_initial, separate sibling key prefix, adopt existing host inputs/protections, only local synthetic tests (use available restic). 12GB bound, no forget/prune/deletion. Plan 30 day initial retention review. Include complete 52-table dump, counters, bindings, immutable media, approved nonsecret release materials and manifest, independent recovery identity. Work with WI060 on interfaces.
DoD: Test exact restore and fault rejects, predecessor unchanged, wrong namespace blocked. Report actionable production requirements and path API early.
Constraints/Forbidden: MA only for remote access and runtime decisions. No live or private credentials, outside contact, Git writes, operational changes, original evidence edits or tests against real users. No further delegation. Preserve worktree and existing application artifacts.

[ACCEPTANCE CRITERIA]
Functional:
- [ ] Test exact restore and fault rejects, predecessor unchanged, wrong namespace blocked. Report actionable production requirements and path API early.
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
WI038/046/053/054 and b2_cutover + b2_native.
Repro/Logs: build/WI-20261213-ATS-058/ (local only); test and create-wi-evidence-pack per REQ.

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261213-ATS-058-summary.md (Korean summary, risks, approval points)
Agent-facing -> deliverables/agent/WI-20261213-ATS-058-evidence-pack.md (English evidence, reproducibility, provenance, tests, rollback)
Handoff Packet -> deliverables/agent/WI-20261213-ATS-058-handoff.md

[TRACEABILITY REQUIREMENTS]
Record evidence pointers, commands, outcomes, test bounds, rollback, current open conditions. No private identities or raw production material. Report findings to MA immediately.
