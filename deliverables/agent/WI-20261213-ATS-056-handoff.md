[WI HEADER]
WI ID: WI-20261213-ATS-056
REQ: REQ-20261213-ATS-006
Agent: se
Depends On: 052
Blocks: 054
Session: none

[WI SUMMARY]
Why: Supply the standalone B2 service candidate required after proving the limited WI052 credential handoff. Avoid inheriting the B1 service's write paths and dependency.
Scope (in/out): Local bounded tests only with no network or live access. Produce a full atstudio.service template for a B2 installation distinct from B1, consumed in place only after an approved fence. Pin to a dedicated atstudio-b2-db.service and loopback 13316, separate genuine B2 storage roots, exclusions and continuity. No B1 dependencies or inherited B1 settings. Prefer explicit new absolute roots in a minimal new launcher built from verified WI052 so that backup and app can check the same host files. Never redirect/move the original B1 media. No weakening of WI052. No premature activation where host conditions unproven.
DoD: Verify the final credential-only and path handoff in a disposable Linux environment, prove failure without separate B2 DB prerequisite or write surfaces, non-access to B1, designated B2 surfaces only. Explain exact difference between process simulation and application activation. Existing verified artifacts must remain unchanged. Bound time and avoid any real private data.
Constraints/Forbidden: MA only for remote access and runtime decisions. No live or private credentials, outside contact, Git writes, operational changes, original evidence edits or tests against real users. No further delegation. Preserve worktree and existing application artifacts.

[ACCEPTANCE CRITERIA]
Functional:
- [ ] Verify the final credential-only and path handoff in a disposable Linux environment, prove failure without separate B2 DB prerequisite or write surfaces, non-access to B1, designated B2 surfaces only. Explain exact difference between process simulation and application activation. Existing verified artifacts must remain unchanged. Bound time and avoid any real private data.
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
WI041/046/052, deploy/single-vps systemd, b2 backup roots. Source B1 service has Requires+After atstudio-db.service, ReadWritePaths B1 roots. Target standalone service no B1 path writes, verified only, no enabling.
Repro/Logs: build/WI-20261213-ATS-056/ (local only); test and create-wi-evidence-pack per REQ.

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261213-ATS-056-summary.md (Korean summary, risks, approval points)
Agent-facing -> deliverables/agent/WI-20261213-ATS-056-evidence-pack.md (English evidence, reproducibility, provenance, tests, rollback)
Handoff Packet -> deliverables/agent/WI-20261213-ATS-056-handoff.md

[TRACEABILITY REQUIREMENTS]
Record evidence pointers, commands, outcomes, test bounds, rollback, current open conditions. No private identities or raw production material. Report findings to MA immediately.
