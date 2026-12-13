[WI HEADER]
WI ID: WI-20261213-ATS-067
REQ: REQ-20261213-ATS-006
Agent: se
Depends On: 064
Blocks: 068
Session: none

[WI SUMMARY]
Why: Combine B2 activation and operational fence using existing approved app, policy and mail contracts.
Scope (in/out): Implement callable scripts/deployment/b2_cutover_host/services*.py. Locked stage, B1 writer stop and prevention of automatic restart, actual WI056 service overlay, storage identities, activate application, mail sender and nginx switching or pre-admission recovery. No external effects. Coordinate boundaries with MA.
DoD: Operator integration and safe failure states. Test staging and refusal with synthetic inputs. Exact configuration, dependencies and operator help.
Constraints/Forbidden: MA only for remote access and runtime decisions. No live or private credentials, outside contact, Git writes, operational changes, original evidence edits or tests against real users. No further delegation. Preserve worktree and existing application artifacts.

[ACCEPTANCE CRITERIA]
Functional:
- [ ] Operator integration and safe failure states. Test staging and refusal with synthetic inputs. Exact configuration, dependencies and operator help.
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
scripts/deployment/b2_release_check/, WI046, WI056, WI063, WI064
Repro/Logs: build/WI-20261213-ATS-067/ (local only); test and create-wi-evidence-pack per REQ.

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261213-ATS-067-summary.md (Korean summary, risks, approval points)
Agent-facing -> deliverables/agent/WI-20261213-ATS-067-evidence-pack.md (English evidence, reproducibility, provenance, tests, rollback)
Handoff Packet -> deliverables/agent/WI-20261213-ATS-067-handoff.md

[TRACEABILITY REQUIREMENTS]
Record evidence pointers, commands, outcomes, test bounds, rollback, current open conditions. No private identities or raw production material. Report findings to MA immediately.
