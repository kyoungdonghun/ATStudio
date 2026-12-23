[WI HEADER]
WI ID: WI-20261223-ATS-010
REQ: REQ-20261223-ATS-001
Agent: cr
Depends On: 006
Blocks: Area-specific remediation or independent verification

[WI SUMMARY]
Why: Independent review of WI006 and current PC release integration
Scope and DoD: Review registration semantics across user service, guards and UI, prove acceptance/rejection and B2 compatibility. Fix concrete problems. Assemble PC Java and web locally preserving historical release evidence. After verifying contents update ONLY offline NHN trial literal digests and required PC edge allowlist for new assets. Never approve real operator fingerprint or use pc_operator for real runs. Verify actual new browser/JAR/SMTP fixture with python -I -B scripts/nhn_mail/trial.py. Coordinate PC port ownership.
Constraints: Local only. No Git writes, production or external access, private inputs, provider calls, real data, schedule changes, live keys or unblocking commercial access. Preserve unrelated work.

[ACCEPTANCE CRITERIA]
Functional: Trace outcomes and follow-ups to concrete files or dated tests. Distinguish offline rehearsal from actual results.
Performance: Bounded local evidence, no real load.
Quality: Targeted checks for changes, clear limitations and rollback, anonymous outputs.

[INPUT POINTERS]
Tier 0
- docs/standards/core-principles.md
- docs/standards/development-standards.md
- docs/standards/documentation-standards.md
- docs/standards/glossary.md
Tier 1
- docs/policies/security-policy.md
- docs/policies/quality-gates.md
- docs/architecture/system-design.md
Tier 2
- docs/index.md#current-decision-entry
- .agents/skills/react-best-practices/AGENTS.md and docs/standards/frontend-standards.md where React applies
- deliverables/user/REQ-20261223-ATS-001.md
- deliverables/user/REQ-20261220-ATS-031.md and WI-20261220-ATS-121-summary.md
- deliverables/agent/WI-20261223-ATS-006-evidence-pack.md, scripts/nhn_mail/trial.py, scripts/validation/sales_pc, WI-20261220-ATS-139-evidence-pack.md

[OUTPUT CONTRACT]
- deliverables/user/WI-20261223-ATS-010-summary.md
- deliverables/agent/WI-20261223-ATS-010-evidence-pack.md
- deliverables/agent/WI-20261223-ATS-010-handoff.md

[TRACEABILITY REQUIREMENTS]
Use create-wi-evidence-pack per .claude/config/context-injection-rules.json, include references, commands, tests, exclusions and rollback. Report any failed attempt.
