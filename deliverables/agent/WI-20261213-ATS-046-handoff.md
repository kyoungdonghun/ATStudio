[WI HEADER]
WI ID: WI-20261213-ATS-046
REQ: REQ-20261213-ATS-006
Agent: qa-integ
Depends On: 042,043,044,045
Blocks: 047
Session: none

[WI SUMMARY]
Why: Build an exact B2-only shipping candidate from WI044 + WI045 with a matching unarmed backup verifier and sender.
Scope (in/out): Local-only source for reproducible adapter under scripts/deployment/b2_release_check and artifacts only in build/WI-20261213-ATS-046. Preserve all previous pins and products. Compare class and asset deltas, generate explicit updated asset set SHA and count, activate non-ad campaign dispatch only with B2 blocks tested.
DoD: Protect strict inputs while testing updated release/worker preflight and sender dry. Reproducible SHA256SUMS, delivery packages, evidence of safe rejection on drift. Document any remaining field criteria. Never use real credentials or live servers.
Constraints/Forbidden: MA only for remote access and runtime decisions. No live or private credentials, outside contact, Git writes, operational changes, original evidence edits or tests against real users. No further delegation. Preserve worktree and existing application artifacts.

[ACCEPTANCE CRITERIA]
The user approved a separate B2 application cap of 500 email recipients/month, 15/address/day, max ~248 KRW/month at 0.45 KRW plus VAT per recipient. Implement this in a distinct candidate policy, not a fictional remaining_free value. Keep previous baselines. Verify no marketing relay sends (including kind 25), and preserve authenticated operational, billing and administrative delivery.
Functional:
- [ ] Protect strict inputs while testing updated release/worker preflight and sender dry. Reproducible SHA256SUMS, delivery packages, evidence of safe rejection on drift. Document any remaining field criteria. Never use real credentials or live servers.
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
scripts/deployment/backup/b2_evening/release_029.py, WI033, WI041, WI042, WI043, WI044 and WI045.
Repro/Logs: build/WI-20261213-ATS-046/ (local only); test and create-wi-evidence-pack per REQ.

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261213-ATS-046-summary.md (Korean summary, risks, approval points)
Agent-facing -> deliverables/agent/WI-20261213-ATS-046-evidence-pack.md (English evidence, reproducibility, provenance, tests, rollback)
Handoff Packet -> deliverables/agent/WI-20261213-ATS-046-handoff.md

[TRACEABILITY REQUIREMENTS]
Record evidence pointers, commands, outcomes, test bounds, rollback, current open conditions. No private identities or raw production material. Report findings to MA immediately.
