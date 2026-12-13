[WI HEADER]
WI ID: WI-20261213-ATS-055
REQ: REQ-20261213-ATS-006
Agent: sa
Depends On: 049,053
Blocks: 054
Session: none

[WI SUMMARY]
Why: Remove the need to change legacy privileges for the approved transition, and quantify a fenced rehearsal.
Scope (in/out): Local disposable synthetic only. With the existing 040/049 harness try a private logical B1 copy into a throwaway MySQL isolated from both originals and destination, e.g. pinned schema+row-only dump and counters from a frozen source. Use only known read-only SQL on original, dedicated SELECT-only reader on throwaway instance with complete schema visibility cross-checked by trusted owner, no legacy GRANT or new access to original. WI049 operates against that disposable copy, B2 isolated. No weakening existing guards. Do not transfer or capture privileged credentials. Do not use a physical copy of historic mysql system schema. Keep solution short using prior helpers.
DoD: Prove local 43 table schema, all rows/counters match and protected account isolation; 52-table B2 match while source unchanged, detect source drift/different UUID/missing reader privileges. Report wall times for synthetic run and remaining Linux fence or privilege requirements. If no safe route, state narrow issue and avoid adding untested code.
Constraints/Forbidden: MA only for remote access and runtime decisions. No live or private credentials, outside contact, Git writes, operational changes, original evidence edits or tests against real users. No further delegation. Preserve worktree and existing application artifacts.

[ACCEPTANCE CRITERIA]
Functional:
- [ ] Prove local 43 table schema, all rows/counters match and protected account isolation; 52-table B2 match while source unchanged, detect source drift/different UUID/missing reader privileges. Report wall times for synthetic run and remaining Linux fence or privilege requirements. If no safe route, state narrow issue and avoid adding untested code.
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
WI040,049,053, scripts/deployment/b2_data_transition. VPS has no scoped SELECT-only account. No Linux/SSH/server action in this WI.
Repro/Logs: build/WI-20261213-ATS-055/ (local only); test and create-wi-evidence-pack per REQ.

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261213-ATS-055-summary.md (Korean summary, risks, approval points)
Agent-facing -> deliverables/agent/WI-20261213-ATS-055-evidence-pack.md (English evidence, reproducibility, provenance, tests, rollback)
Handoff Packet -> deliverables/agent/WI-20261213-ATS-055-handoff.md

[TRACEABILITY REQUIREMENTS]
Record evidence pointers, commands, outcomes, test bounds, rollback, current open conditions. No private identities or raw production material. Report findings to MA immediately.
