[WI HEADER]
WI ID: WI-20261213-ATS-050
REQ: REQ-20261213-ATS-006
Agent: qa-integ
Depends On: 043,044,045
Blocks: 047
Session: none

[WI SUMMARY]
Why: Prove revised B2 jar+UI+trial policy in one isolated local signup and reconsent flow.
Scope (in/out): Adapt previous WI039/029 synthetic local harness without modifying predecessors. Use actual approved offline review Korean bodies and mock date plus only synthetic participants if possible, never log private data or move private files outside authorized ignored build paths. If privacy or safety issue, use same-shaped synthetic data. Prevent any external requests/SMTP.
DoD: Demonstrate matching fingerprints, stored selection, omitted company phone, desktop/mobile route handling, signup and reconsent, document landing. Do not weaken probes. Record what was not physically verified, quit services.
Constraints/Forbidden: MA only for remote access and runtime decisions. No live or private credentials, outside contact, Git writes, operational changes, original evidence edits or tests against real users. No further delegation. Preserve worktree and existing application artifacts.

[ACCEPTANCE CRITERIA]
Functional:
- [ ] Demonstrate matching fingerprints, stored selection, omitted company phone, desktop/mobile route handling, signup and reconsent, document landing. Do not weaken probes. Record what was not physically verified, quit services.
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
scripts/deployment/b2_policy/rehearse.py, WI043 (review-yu0pan8m), WI044, WI045.
Repro/Logs: build/WI-20261213-ATS-050/ (local only); test and create-wi-evidence-pack per REQ.

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261213-ATS-050-summary.md (Korean summary, risks, approval points)
Agent-facing -> deliverables/agent/WI-20261213-ATS-050-evidence-pack.md (English evidence, reproducibility, provenance, tests, rollback)
Handoff Packet -> deliverables/agent/WI-20261213-ATS-050-handoff.md

[TRACEABILITY REQUIREMENTS]
Record evidence pointers, commands, outcomes, test bounds, rollback, current open conditions. No private identities or raw production material. Report findings to MA immediately.
