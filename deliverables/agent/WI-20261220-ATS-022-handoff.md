[WI HEADER]
WI ID: WI-20261220-ATS-022
REQ: REQ-20261220-ATS-007
Agent: re
Session: none
Depends On: WI-20261220-ATS-021 finding
Blocks: -
[WI SUMMARY]
Why: Test equality of synthetic file manifests and a frozen final status after two local copies.
Scope (in/out): Pure data comparison assertions and in-memory Python unit tests only. In scripts/validation/synthetic-full-restore/rehearse_b2_erasure.py use the existing manifest and record APIs. No Java changes, no account operations, no running integration commands. See WI021 handoff for background only.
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
Repro: Unit tests on in-memory examples only, MA handles existing local regression tests separately.
[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261220-ATS-022-summary.md in Korean
Agent-facing -> deliverables/agent/WI-20261220-ATS-022-evidence-pack.md via create-wi-evidence-pack
Handoff Packet -> deliverables/agent/WI-20261220-ATS-022-handoff.md
[TRACEABILITY REQUIREMENTS]
Preserve existing results on shared main 2076274, identify defects, changes, blockers and rollback.
