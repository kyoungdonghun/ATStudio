[WI HEADER]
WI ID: WI-20261213-ATS-043
REQ: REQ-20261213-ATS-006
Agent: pg
Depends On: 039
Blocks: 046
Session: none

[WI SUMMARY]
Why: Prepare B2 trial policy inputs consistent with new decisions.
Scope (in/out): Use only private local approved review texts from WI007. Use an offline reproducible tool in scripts/deployment/b2_policy for declarations and safety checks, no PII in tracked files or tool messages. Keep originals intact; outputs under private ignored build/WI-20261213-ATS-043.
DoD: Produce Korean trial-only values for signup 01/03/04 and 02 public policy and publisher information as UTF-8 files, explicit release date input, validate byte/character/version and identify any unresolved necessary factual or user decision. No unsourced promises or invented numbers. Do not enable public use of drafts.
Constraints/Forbidden: MA only for remote access and runtime decisions. No live or private credentials, outside contact, Git writes, operational changes, original evidence edits or tests against real users. No further delegation. Preserve worktree and existing application artifacts.

[ACCEPTANCE CRITERIA]
Functional:
- [ ] Produce Korean trial-only values for signup 01/03/04 and 02 public policy and publisher information as UTF-8 files, explicit release date input, validate byte/character/version and identify any unresolved necessary factual or user decision. No unsourced promises or invented numbers. Do not enable public use of drafts.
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
12/12 WI007, 12/13 WI039, actual data and retention code, latest user decisions in REQ.
Repro/Logs: build/WI-20261213-ATS-043/ (local only); test and create-wi-evidence-pack per REQ.

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261213-ATS-043-summary.md (Korean summary, risks, approval points)
Agent-facing -> deliverables/agent/WI-20261213-ATS-043-evidence-pack.md (English evidence, reproducibility, provenance, tests, rollback)
Handoff Packet -> deliverables/agent/WI-20261213-ATS-043-handoff.md

[TRACEABILITY REQUIREMENTS]
Record evidence pointers, commands, outcomes, test bounds, rollback, current open conditions. No private identities or raw production material. Report findings to MA immediately.
