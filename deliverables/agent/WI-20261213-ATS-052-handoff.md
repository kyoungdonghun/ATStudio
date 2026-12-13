[WI HEADER]
WI ID: WI-20261213-ATS-052
REQ: REQ-20261213-ATS-006
Agent: se
Depends On: 046,048
Blocks: 054
Session: none

[WI SUMMARY]
Why: Connect the encrypted TEST pair to the candidate service in isolation, keeping authorization explicit.
Scope (in/out): Build minimal local B2-only credential handoff under scripts/deployment/b2_release_check, no modification of already sealed WI046 release. Reuse WI048 pins, WI046 policy and existing runtime. Provide deployable service fragment and validated bounded consumer using only designated credential path. Local synthetic credentials only. Do not run Java app on operator settings, no service changes.
DoD: Show correct TEST-only input reaches intended child without argv/disk/log leakage, rejects malformed/mismatched or non-TEST credentials, wrong permissions and duplicate keys; explain precise effective service and handoff, isolated Linux if feasible, no real secrets.
Constraints/Forbidden: MA only for remote access and runtime decisions. No live or private credentials, outside contact, Git writes, operational changes, original evidence edits or tests against real users. No further delegation. Preserve worktree and existing application artifacts.

[ACCEPTANCE CRITERIA]
Functional:
- [ ] Show correct TEST-only input reaches intended child without argv/disk/log leakage, rejects malformed/mismatched or non-TEST credentials, wrong permissions and duplicate keys; explain precise effective service and handoff, isolated Linux if feasible, no real secrets.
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
WI041, WI046, WI048, deploy/single-vps, scripts/deployment/b2_release_check. Coordinate with MA before any re-use of a running VM.
Repro/Logs: build/WI-20261213-ATS-052/ (local only); test and create-wi-evidence-pack per REQ.

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261213-ATS-052-summary.md (Korean summary, risks, approval points)
Agent-facing -> deliverables/agent/WI-20261213-ATS-052-evidence-pack.md (English evidence, reproducibility, provenance, tests, rollback)
Handoff Packet -> deliverables/agent/WI-20261213-ATS-052-handoff.md

[TRACEABILITY REQUIREMENTS]
Record evidence pointers, commands, outcomes, test bounds, rollback, current open conditions. No private identities or raw production material. Report findings to MA immediately.
