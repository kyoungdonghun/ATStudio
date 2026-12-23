[WI HEADER]
WI ID: WI-20261223-ATS-052
REQ: REQ-20261223-ATS-007
Agent: qa-integ
Depends On: -
Blocks: -

[WI SUMMARY]
Why: Roadmap 14 held actions
Scope (in/out): 정산 반입·누락 대조·결제 불일치 처리 13·14·16. Local ordinary browser, Spring and isolated database.
DoD: Exercise success, rejection and persistence. Repair confirmed defects and retest.
Constraints/Forbidden: Local synthetic only. No outside access, deployment, live data, payment, mail, git, download or schedule changes.

[ACCEPTANCE CRITERIA]
Functional: Real UI and ledger evidence with bounded synthetic dependencies.
Performance: No external load.
Quality: Targeted checks and evidence, no private output.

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
- docs/index.md#current-decision-entry and docs/current-operations.md
- deliverables/user/REQ-20261223-ATS-007.md and WI-20261223-ATS-043,048,050 summaries and evidence
- scripts/validation/held-browser and scripts/validation/sales_held_operations.psv

[OUTPUT CONTRACT]
- scripts/validation/held-settle with own port 19452 and build/wi052
- deliverables/user/WI-20261223-ATS-052-summary.md
- deliverables/agent/WI-20261223-ATS-052-evidence-pack.md

[TRACEABILITY REQUIREMENTS]
Document injected sources, actual results, failures and recovery, limits and rollback via create-wi-evidence-pack.
