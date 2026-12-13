[WI HEADER]
WI ID: WI-20261212-ATS-036
REQ: REQ-20261212-ATS-008
Agent: se
Depends On: -
Blocks: 039

[WI SUMMARY]
Create a separately reproducible cutover worker under scripts/deployment/backup/b2_cutover using the verified WI031 unarmed package. Require exactly 14 preserved historical points and a distinct, verified B1 pre-cutover snapshot as the 15th and predecessor. Check that snapshot against the prior COMPLETE state and custody, repository and full ID set, incl. day 1 through 7, no permissive numeric widening. Preserve native authority, signed receipts, budgets, old pins and WI031 tests. Reuse production paths through small guarded changes with no duplicated tree. Build new local ZIP, tests, unarmed repro docs.
Constraints: Synthetic local work only for agents. MA alone may use the existing pinned read-only operator for the approved observations. No other remote or network access, private input, real mail, charge, installation, activation, Git writes or production mutation. No changes to historical ZIPs, evidence or live B1 code. Preserve others' changes.

[ACCEPTANCE CRITERIA]
- [ ] Test positive, missing, conflicting and failed cases. Preserve prior evidence. Hold on uncertainty.
- [ ] Redact all outputs. No data deletion or implicit authority. No new dependencies. Separate actual observations from synthetic checks.
- [ ] Include source and artifact identity and repeatable scoped results.

[INPUT POINTERS]
Tier 0 docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md
Tier 1 docs/policies/security-policy.md, docs/policies/quality-gates.md
Tier 2 docs/index.md, deliverables/user/REQ-20261212-ATS-008.md, deliverables/agent/WI-20261212-ATS-{001,020,021,024,028,029,030,031,032,033,034,035}-evidence-pack.md, scripts/deployment/backup/{b2_native,b2_rehearsal,successor,daily_native}, build/WI-20261212-ATS-031/b2-daily.zip
.agents/skills/react-best-practices/AGENTS.md and docs/standards/frontend-standards.md (stack pointer, no frontend changes)

[OUTPUT CONTRACT]
Use create-wi-evidence-pack. Write deliverables/user/WI-20261212-ATS-036-summary.md in Korean and deliverables/agent/WI-20261212-ATS-036-evidence-pack.md in English. Handoff deliverables/agent/WI-20261212-ATS-036-handoff.md.

[TRACEABILITY REQUIREMENTS]
Identify changed paths, commands, test counts, previous failures, evidence, rollback and limits. Use only fresh build/WI-20261212-ATS-036 for local outputs.
