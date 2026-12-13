[WI HEADER]
WI ID: WI-20261213-ATS-062
REQ: REQ-20261213-ATS-006
Agent: pg
Depends On: 059
Blocks: 064
Session: none

[WI SUMMARY]
Why: Provide independent operator custody and freshness for the B2 window.
Scope (in/out): Local Windows user DPAPI and current-user ACL, generated Ed25519 signing key, exclusion encryption material via domain-separated derivation from existing restic secret on VPS only, independent journal, challenge and OPEN before exposure. Synthetic only. No private locations.
DoD: Bounded private test. Verify restarts, stale, concurrent and corrupted state fail closed. Specify exact API and off-host recovery limits.
Constraints/Forbidden: MA only for remote access and runtime decisions. No live or private credentials, outside contact, Git writes, operational changes, original evidence edits or tests against real users. No further delegation. Preserve worktree and existing application artifacts.

[ACCEPTANCE CRITERIA]
Functional:
- [ ] Bounded private test. Verify restarts, stale, concurrent and corrupted state fail closed. Specify exact API and off-host recovery limits.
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
scripts/deployment/b2_history/, scripts/deployment/backup/private-custody.ps1, WI059
Repro/Logs: build/WI-20261213-ATS-062/ (local only); test and create-wi-evidence-pack per REQ.

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261213-ATS-062-summary.md (Korean summary, risks, approval points)
Agent-facing -> deliverables/agent/WI-20261213-ATS-062-evidence-pack.md (English evidence, reproducibility, provenance, tests, rollback)
Handoff Packet -> deliverables/agent/WI-20261213-ATS-062-handoff.md

[TRACEABILITY REQUIREMENTS]
Record evidence pointers, commands, outcomes, test bounds, rollback, current open conditions. No private identities or raw production material. Report findings to MA immediately.
