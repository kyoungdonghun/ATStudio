[WI HEADER]
WI ID: WI-20261213-ATS-057
REQ: REQ-20261213-ATS-006
Agent: sa
Depends On: 055
Blocks: 054
Session: none

[WI SUMMARY]
Why: Turn the synthetic-only relay into a bounded callable for a later trusted operator. Remove fixture-only assumptions and measure synthetic scale.
Scope (in/out): Use a new reusable private adapter under scripts/deployment/b2_data_transition with source read-only sessions, pinned original+relay, authority and fence callback rechecks, byte cap before unbounded allocation, and counter restore not requiring exactly three mismatches. Never read original mysql.* or transfer login credentials. Reuse verified WI049 where appropriate. Keep existing tested files unchanged. No deployment, no real data.
DoD: Exercise against production-sized synthetic row count ~2941 with at least non-ASCII, null and counter gaps and validate size cap rejection, sealed settings, original 43, copied 43 and new 52 contents. Distinguish unproven host responsibilities. No new CLI accepting arbitrary queries, no sensitive logs.
Constraints/Forbidden: MA only for remote access and runtime decisions. No live or private credentials, outside contact, Git writes, operational changes, original evidence edits or tests against real users. No further delegation. Preserve worktree and existing application artifacts.

[ACCEPTANCE CRITERIA]
Functional:
- [ ] Exercise against production-sized synthetic row count ~2941 with at least non-ASCII, null and counter gaps and validate size cap rejection, sealed settings, original 43, copied 43 and new 52 contents. Distinguish unproven host responsibilities. No new CLI accepting arbitrary queries, no sensitive logs.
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
WI040, WI049, WI053, WI055. Coordinate regression harness with independent reviewer.
Repro/Logs: build/WI-20261213-ATS-057/ (local only); test and create-wi-evidence-pack per REQ.

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261213-ATS-057-summary.md (Korean summary, risks, approval points)
Agent-facing -> deliverables/agent/WI-20261213-ATS-057-evidence-pack.md (English evidence, reproducibility, provenance, tests, rollback)
Handoff Packet -> deliverables/agent/WI-20261213-ATS-057-handoff.md

[TRACEABILITY REQUIREMENTS]
Record evidence pointers, commands, outcomes, test bounds, rollback, current open conditions. No private identities or raw production material. Report findings to MA immediately.
