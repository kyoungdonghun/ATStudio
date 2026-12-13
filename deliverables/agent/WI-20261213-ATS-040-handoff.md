[WI HEADER]
WI ID: WI-20261213-ATS-040
REQ: REQ-20261213-ATS-006
Agent: sa
Depends On: 038
Blocks: 042
Session: none

[WI SUMMARY]
Why: Prepare safe non-destructive B1 to B2 data cutover and return.
Scope (in/out): Audit transition order, activation and visibility, migration(s), pilot grant roster and exclusions, rehearse against disposable local data. Reuse existing tooling and bridge missing migration and rollback preflight checks under scripts/deployment/b2_data_transition only, no production data.
DoD: Show exactly how to identify and preserve B1, trial enrollments and all track permissions, prove data safety and post-write limits, report concrete prerequisites to MA.
Constraints/Forbidden: MA only for remote access and runtime decisions. No live or private credentials, outside contact, Git writes, operational changes, original evidence edits or tests against real users. No further delegation. Preserve worktree and existing application artifacts.

[ACCEPTANCE CRITERIA]
Functional:
- [ ] Show exactly how to identify and preserve B1, trial enrollments and all track permissions, prove data safety and post-write limits, report concrete prerequisites to MA.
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
scripts/database, scripts/deployment/b2_enrollment*, scripts/validation/synthetic-full-restore, deliverables/agent/WI-20261213-ATS-{014,018}-evidence-pack.md
Repro/Logs: build/WI-20261213-ATS-040/ (local only); test and create-wi-evidence-pack per REQ.

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261213-ATS-040-summary.md (Korean summary, risks, approval points)
Agent-facing -> deliverables/agent/WI-20261213-ATS-040-evidence-pack.md (English evidence, reproducibility, provenance, tests, rollback)
Handoff Packet -> deliverables/agent/WI-20261213-ATS-040-handoff.md

[TRACEABILITY REQUIREMENTS]
Record evidence pointers, commands, outcomes, test bounds, rollback, current open conditions. No private identities or raw production material. Report findings to MA immediately.
