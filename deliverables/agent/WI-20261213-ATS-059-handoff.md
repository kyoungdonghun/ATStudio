[WI HEADER]
WI ID: WI-20261213-ATS-059
REQ: REQ-20261213-ATS-006
Agent: pg
Depends On: 054
Blocks: 061
Session: none

[WI SUMMARY]
Why: Protect B2 exclusion history independently against loss, tampering, truncation and stale snapshots after nightly check.
Scope (in/out): Implement a bounded usable encrypted off-host ledger mirror and restore verifier under scripts/deployment/b2_history, separate object prefix from B1 and B2 initial; no cloud credential in app. Keep fail-closed when latest head not proven. Reuse appropriate current implementation. Local tests only.
DoD: Exercise sealed pilot, withdrawal, close, stale remote vs local, retention, unknown writes, missing head, rollback, no overwrite. Identify precise requirements for guarantee of freshness on VPS loss and what is implemented.
Constraints/Forbidden: MA only for remote access and runtime decisions. No live or private credentials, outside contact, Git writes, operational changes, original evidence edits or tests against real users. No further delegation. Preserve worktree and existing application artifacts.

[ACCEPTANCE CRITERIA]
Functional:
- [ ] Exercise sealed pilot, withdrawal, close, stale remote vs local, retention, unknown writes, missing head, rollback, no overwrite. Identify precise requirements for guarantee of freshness on VPS loss and what is implemented.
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
WI053/054, B2TrialExclusions, b2_native and b2_link.
Repro/Logs: build/WI-20261213-ATS-059/ (local only); test and create-wi-evidence-pack per REQ.

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261213-ATS-059-summary.md (Korean summary, risks, approval points)
Agent-facing -> deliverables/agent/WI-20261213-ATS-059-evidence-pack.md (English evidence, reproducibility, provenance, tests, rollback)
Handoff Packet -> deliverables/agent/WI-20261213-ATS-059-handoff.md

[TRACEABILITY REQUIREMENTS]
Record evidence pointers, commands, outcomes, test bounds, rollback, current open conditions. No private identities or raw production material. Report findings to MA immediately.
