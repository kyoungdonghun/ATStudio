[WI HEADER]
WI ID: WI-20261213-ATS-051
REQ: REQ-20261213-ATS-006
Agent: re
Depends On: 044,045
Blocks: 047
Session: none

[WI SUMMARY]
Why: Bring the bounded synthetic field rehearsal up to date with the WI044/046 release and provide exact reproducibility checks.
Scope (in/out): Reuse WI031 and WI035-v8 guarded isolation, make distinct new fixed WI051 directory on target if needed for first use, no overwriting old archives/receipts. Local changes only to new release-specific script under scripts/validation or scripts/deployment/backup/b2_field_run plus ignored WI051 temporary outputs. Explicitly bind JAR hash, verify original WI035-v8 guards and all schema/tool/allowlist/time boundaries. No SSH, transport, staging, target, secrets, scheduling or B1 changes.
DoD: Produce locally checked successor rehearsal and field runner or identify exact blockers with evidence. Preserve negative controls, backup worker can remain inert fixture per previous rehearsal. Report hashes and remaining old field inputs and how a validated flat local layout could be run; no active target or new authorization.
Constraints/Forbidden: MA only for remote access and runtime decisions. No live or private credentials, outside contact, Git writes, operational changes, original evidence edits or tests against real users. No further delegation. Preserve worktree and existing application artifacts.

[ACCEPTANCE CRITERIA]
Functional:
- [ ] Produce locally checked successor rehearsal and field runner or identify exact blockers with evidence. Preserve negative controls, backup worker can remain inert fixture per previous rehearsal. Report hashes and remaining old field inputs and how a validated flat local layout could be run; no active target or new authorization.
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
scripts/validation/verify_b2_wi031.py; build/WI-20261213-ATS-035/field_v8.py; WI038 field evidence, WI044 JAR and new frontend from WI045 and release WI046.
Repro/Logs: build/WI-20261213-ATS-051/ (local only); test and create-wi-evidence-pack per REQ.

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261213-ATS-051-summary.md (Korean summary, risks, approval points)
Agent-facing -> deliverables/agent/WI-20261213-ATS-051-evidence-pack.md (English evidence, reproducibility, provenance, tests, rollback)
Handoff Packet -> deliverables/agent/WI-20261213-ATS-051-handoff.md

[TRACEABILITY REQUIREMENTS]
Record evidence pointers, commands, outcomes, test bounds, rollback, current open conditions. No private identities or raw production material. Report findings to MA immediately.
