[WI HEADER]
WI ID: WI-20261213-ATS-053
REQ: REQ-20261213-ATS-006
Agent: sa
Depends On: 049
Blocks: 054
Session: none

[WI SUMMARY]
Why: Validate the safe recovery path across one-shot B2 enrollment and later withdrawal.
Scope (in/out): Local synthetic isolation only. Reuse WI040/049, current WI044 JAR and existing recovery controls. Exercise loss/recovery of a local DB copy after enrollment with independent exclusion ledger; compare rejecting pre-enrollment B1, stale restored user, pending seal or missing authority. Minimal new local proof under scripts/deployment/b2_data_transition, no alteration to old pins or source.
DoD: Demonstrate a closed-world restore with 30 simulated pilots, correct reconsent state and withdrawal replay or identify exact remaining blocker. State tested recovery procedure, practical offline reconciliation and host requirements. Never reseed to work around a failed claim.
Constraints/Forbidden: MA only for remote access and runtime decisions. No live or private credentials, outside contact, Git writes, operational changes, original evidence edits or tests against real users. No further delegation. Preserve worktree and existing application artifacts.

[ACCEPTANCE CRITERIA]
Functional:
- [ ] Demonstrate a closed-world restore with 30 simulated pilots, correct reconsent state and withdrawal replay or identify exact remaining blocker. State tested recovery procedure, practical offline reconciliation and host requirements. Never reseed to work around a failed claim.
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
WI040, WI044, WI049, ADR-20261212-001, service trial ledger replay, backup material. Use local disposable Windows databases only or local fixture.
Repro/Logs: build/WI-20261213-ATS-053/ (local only); test and create-wi-evidence-pack per REQ.

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261213-ATS-053-summary.md (Korean summary, risks, approval points)
Agent-facing -> deliverables/agent/WI-20261213-ATS-053-evidence-pack.md (English evidence, reproducibility, provenance, tests, rollback)
Handoff Packet -> deliverables/agent/WI-20261213-ATS-053-handoff.md

[TRACEABILITY REQUIREMENTS]
Record evidence pointers, commands, outcomes, test bounds, rollback, current open conditions. No private identities or raw production material. Report findings to MA immediately.
