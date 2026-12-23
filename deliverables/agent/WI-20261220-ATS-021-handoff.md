[WI HEADER]
WI ID: WI-20261220-ATS-021
REQ: REQ-20261220-ATS-007
Agent: cr
Session: none
Depends On: WI-20261220-ATS-018
Blocks: -
[WI SUMMARY]
Why: Independent review of stage 9 older B2 snapshot erasure.
Scope (in/out): scripts/validation/synthetic-full-restore/rehearse_b2_erasure.py, B2TrialErasureMysqlFixture.java and new scoped tests for old restoration. Check stale authority, owner identity, closed replay and old permissions. Sole runner for --restic and default. Maintain inventory imports used by WI019.
DoD: Reproduce defects, repair within validation scope and test both success and rejection.
Constraints/Forbidden: Synthetic disposable local fixtures only. No operational data, real backups, native scheduler, network services outside loopback, external costs, Git history, new dependency or further delegation. No edits to shared operational modules. Signal MA if a product issue arises.
[ACCEPTANCE CRITERIA]
Functional: Block reproducible false positives and verify positive recovery. Preserve original pins and controls.
Performance: Keep work bounded, avoid overlapping fixture runs.
Quality: Report exact commands, results, disposal and remaining limits.
[INPUT POINTERS]
Tier 0: docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md, docs/standards/evidence-pack-standard.md
Tier 1: docs/policies/security-policy.md, docs/policies/quality-gates.md, docs/policies/access-control-policy.md
Tier 2: docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md
REQ/Context: deliverables/user/REQ-20261220-ATS-007.md, deliverables/user/WI-20261219-ATS-020-summary.md, deliverables/agent/WI-20261220-ATS-018-evidence-pack.md and its source references
Files: See scoped ownership above. scripts/validation/synthetic-full-restore/windows_roundtrip.py and scripts/deployment/backup for comparison only.
Repro: Prior evidence commands, Windows Python -B, isolated fixtures.
[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261220-ATS-021-summary.md in Korean
Agent-facing -> deliverables/agent/WI-20261220-ATS-021-evidence-pack.md via create-wi-evidence-pack
Handoff Packet -> deliverables/agent/WI-20261220-ATS-021-handoff.md
[TRACEABILITY REQUIREMENTS]
Preserve existing results on shared main 2076274, identify defects, changes, blockers and rollback.
