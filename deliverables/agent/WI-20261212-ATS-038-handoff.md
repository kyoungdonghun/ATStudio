[WI HEADER]
WI ID: WI-20261212-ATS-038
REQ: REQ-20261212-ATS-008
Agent: pg
Depends On: -
Blocks: 039

[WI SUMMARY]
Build B2-specific reusable Windows poller adapter in scripts/deployment/backup/b2_pc with tests. Exact dated policy ATSMON2 probe and packet binding, isolated storage and credentials, failure, late receipt, restart and day 7 semantics. No reusing pilot enrollment, mail permission or registration. Use real poller and verify via 7 synthetic days in memory. Provide actual callable adapter with explicit dependencies, no live triggers or enrollment. Coordinate interface with integration agent.
Constraints: Synthetic local work only for agents. MA alone may use the existing pinned read-only operator for the approved observations. No other remote or network access, private input, real mail, charge, installation, activation, Git writes or production mutation. No changes to historical ZIPs, evidence or live B1 code. Preserve others' changes.

[ACCEPTANCE CRITERIA]
- [ ] Test positive, missing, conflicting and failed cases. Preserve prior evidence. Hold on uncertainty.
- [ ] Redact all outputs. No data deletion or implicit authority. No new dependencies. Separate actual observations from synthetic checks.
- [ ] Include source and artifact identity and repeatable scoped results.

[INPUT POINTERS]
Tier 0 docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md
Tier 1 docs/policies/security-policy.md, docs/policies/quality-gates.md
Tier 2 docs/index.md, deliverables/user/REQ-20261212-ATS-008.md, deliverables/agent/WI-20261212-ATS-{001,020,021,024,028,029,030,031,032,033,034,035}-evidence-pack.md, scripts/deployment/backup/{b2_native,b2_rehearsal,successor,daily_native}, build/WI-20261212-ATS-031/b2-daily.zip


[OUTPUT CONTRACT]
Use create-wi-evidence-pack. Write deliverables/user/WI-20261212-ATS-038-summary.md in Korean and deliverables/agent/WI-20261212-ATS-038-evidence-pack.md in English. Handoff deliverables/agent/WI-20261212-ATS-038-handoff.md.

[TRACEABILITY REQUIREMENTS]
Identify changed paths, commands, test counts, previous failures, evidence, rollback and limits. Use only fresh build/WI-20261212-ATS-038 for local outputs.
