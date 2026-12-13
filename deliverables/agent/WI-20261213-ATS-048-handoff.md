[WI HEADER]
WI ID: WI-20261213-ATS-048
REQ: REQ-20261213-ATS-006
Agent: pg
Depends On: 041
Blocks: 047
Session: none

[WI SUMMARY]
Why: Provisioning path for the approved, previously pinned TEST billing pair only.
Scope (in/out): Local implementation and tests under scripts/deployment/b2_release_check. Reuse pinned host controls in scripts/validation/vps-selling-web/operator.py, use existing SSH through MA only, ONE private console, Windows getpass, compare designated hashes before transfer and on target, safe fixed target store /etc/credstore.encrypted/atstudio-b2-test with host-bound systemd-creds. No storage of plaintext. No actual key or auth access in delegated work.
DoD: Deliver matching local standalone enrollment tool for MA only including read-only reconciliation of unknown result, refusal to overwrite, typed claims, encrypted credential usable by future dedicated systemd unit. Include native path integration guidance and synthetic tests excluding secrets/target. Ensure deterministic exit and outcome receipt.
Constraints/Forbidden: MA only for remote access and runtime decisions. No live or private credentials, outside contact, Git writes, operational changes, original evidence edits or tests against real users. No further delegation. Preserve worktree and existing application artifacts.

[ACCEPTANCE CRITERIA]
Functional:
- [ ] Deliver matching local standalone enrollment tool for MA only including read-only reconciliation of unknown result, refusal to overwrite, typed claims, encrypted credential usable by future dedicated systemd unit. Include native path integration guidance and synthetic tests excluding secrets/target. Ensure deterministic exit and outcome receipt.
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
deploy/single-vps/restricted-mail/enroll.py, operator.py, WI041 runtime.py. MA prechecked systemd-creds + root 0700 parent, host-key 0400, new child absent.
Repro/Logs: build/WI-20261213-ATS-048/ (local only); test and create-wi-evidence-pack per REQ.

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261213-ATS-048-summary.md (Korean summary, risks, approval points)
Agent-facing -> deliverables/agent/WI-20261213-ATS-048-evidence-pack.md (English evidence, reproducibility, provenance, tests, rollback)
Handoff Packet -> deliverables/agent/WI-20261213-ATS-048-handoff.md

[TRACEABILITY REQUIREMENTS]
Record evidence pointers, commands, outcomes, test bounds, rollback, current open conditions. No private identities or raw production material. Report findings to MA immediately.
