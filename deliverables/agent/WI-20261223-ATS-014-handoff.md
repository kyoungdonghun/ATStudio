[WI HEADER]
WI ID: WI-20261223-ATS-014
REQ: REQ-20261223-ATS-001
Agent: qa-integ
Depends On: 006,007,009
Blocks: Area-specific remediation or independent verification

[WI SUMMARY]
Why: Fresh local storefront and regression checks on current source
Scope and DoD: Check assembled sales JAR contents and web, match manifest and clean-checkout line endings. Build pricing+storefront with offline Gradle/Vite. Re-run selected Chrome local journeys, simulated purchases only. Update new read_restart literal pin only after class/web verification and preserve prior pin history. Verify mixed reads. No other changes beyond test harness defects and evidenced reproduction.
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
- deliverables/agent/WI-20261220-ATS-135-evidence-pack.md, scripts/validation/sales_read_restart.py, scripts/validation/sales_storefront_browser.py, scripts/validation/sales_pair_check.py

[OUTPUT CONTRACT]
- deliverables/user/WI-20261223-ATS-014-summary.md
- deliverables/agent/WI-20261223-ATS-014-evidence-pack.md
- deliverables/agent/WI-20261223-ATS-014-handoff.md

[TRACEABILITY REQUIREMENTS]
Use create-wi-evidence-pack per .claude/config/context-injection-rules.json, include references, commands, tests, exclusions and rollback. Report any failed attempt.
