[WI HEADER]
WI ID: WI-20261213-ATS-083
REQ: REQ-20261213-ATS-007
Agent: se
Depends On: 078
Blocks: 082
Session: none

[WI SUMMARY]
Why: Bounded B2 status/ticket HTTPS route and install
Scope (in/out): scripts/deployment/b2_evening_live/route*.py with fixed commissioning entry. Current B2 site exact pinned new nginx block on existing domain under strict same B1 PC /32 + independent authenticated HTTPS. No new TCP port or SSH policy change. Keep B1 rules unchanged. Secure delta with no-store; no secrets in logs, admission and health check, rollback, synthetic tests.
DoD: Only query status, PUT strictly authenticated Ed25519 daily ticket and GET signed receipt for 7 dates. Route bounded and wire compatible with pc081 and server080. No application changes.
Constraints/Forbidden: MA only for remote access and runtime decisions. No live or private credentials, outside contact, Git writes, operational changes, original evidence edits or tests against real users. No further delegation. Preserve worktree and existing application artifacts.

[ACCEPTANCE CRITERIA]
Functional:
- [ ] Only query status, PUT strictly authenticated Ed25519 daily ticket and GET signed receipt for 7 dates. Route bounded and wire compatible with pc081 and server080. No application changes.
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
deliverables/user/REQ-20261213-ATS-007.md, deliverables/user/REQ-20261213-ATS-{003,004,005}.md, deliverables/agent/WI-20261213-ATS-{029,032,033,038}-evidence-pack.md
scripts/deployment/backup/successor/plan.py, deliverables/agent/WI-20261213-ATS-078-field-addendum.md, deliverables/user/REQ-20261213-ATS-006.md, scripts/deployment/{backup/b2_evening,backup/b2_link,b2_history,b2_initial,b2_cutover_host}
Repro/Logs: build/WI-20261213-ATS-083/ (local only); test and create-wi-evidence-pack per REQ.

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261213-ATS-083-summary.md (Korean summary, risks, approval points)
Agent-facing -> deliverables/agent/WI-20261213-ATS-083-evidence-pack.md (English evidence, reproducibility, provenance, tests, rollback)
Handoff Packet -> deliverables/agent/WI-20261213-ATS-083-handoff.md

[TRACEABILITY REQUIREMENTS]
Record evidence pointers, commands, outcomes, test bounds, rollback, current open conditions. No private identities or raw production material. Report findings to MA immediately.
