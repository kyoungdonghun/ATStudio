[WI HEADER]
WI ID: WI-20261213-ATS-060
REQ: REQ-20261213-ATS-006
Agent: qa-integ
Depends On: 054
Blocks: 061
Session: none

[WI SUMMARY]
Why: Make operational transition and recovery usable with actual DB/app.
Scope (in/out): Build reusable bounded admission and restore harness under scripts/deployment/b2_initial_db based on WI053/057 preserving prior artifacts. Demonstrate actual MySQL and WI044 code 30 pilots, dump with 52 counters for WI058, restore into disposable new DB verify all rows, exclusion freshness, service smoke if possible. Local synthetic only. Coordinate interfaces with WI058/059.
DoD: Use genuine restore not just mock. Report host and fence requirements and obstacles early. No private or production data.
Constraints/Forbidden: MA only for remote access and runtime decisions. No live or private credentials, outside contact, Git writes, operational changes, original evidence edits or tests against real users. No further delegation. Preserve worktree and existing application artifacts.

[ACCEPTANCE CRITERIA]
Functional:
- [ ] Use genuine restore not just mock. Report host and fence requirements and obstacles early. No private or production data.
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
WI040/044/046/049/053/054/056/057 and actual B2 application.
Repro/Logs: build/WI-20261213-ATS-060/ (local only); test and create-wi-evidence-pack per REQ.

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261213-ATS-060-summary.md (Korean summary, risks, approval points)
Agent-facing -> deliverables/agent/WI-20261213-ATS-060-evidence-pack.md (English evidence, reproducibility, provenance, tests, rollback)
Handoff Packet -> deliverables/agent/WI-20261213-ATS-060-handoff.md

[TRACEABILITY REQUIREMENTS]
Record evidence pointers, commands, outcomes, test bounds, rollback, current open conditions. No private identities or raw production material. Report findings to MA immediately.
