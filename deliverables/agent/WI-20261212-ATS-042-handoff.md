[WI HEADER]
WI ID: WI-20261212-ATS-042
REQ: REQ-20261212-ATS-009
Agent: pg
Depends On: -
Blocks: -

[WI SUMMARY]
Prepare PC signer delivery and Windows monitor/alert integration for B2 evening 22:51 signing 23:00 backup 23:35 PC. Reuse WI038, real synthetic Ed25519 and protected handoff including stale/history and failed cases, no real keys. Own b2_evening_pc/. Coordinate WI041.
Constraints: Synthetic local work only for agents. MA alone may use the existing pinned read-only operator for the approved observations. No other remote or network access, private input, real mail, charge, installation, activation, Git writes or production mutation. No changes to historical ZIPs, evidence or live B1 code. Preserve others' changes.

[ACCEPTANCE CRITERIA]
- [ ] Test positive, missing, conflicting and failed cases. Preserve prior evidence. Hold on uncertainty.
- [ ] Redact all outputs. No data deletion or implicit authority. No new dependencies. Separate actual observations from synthetic checks.
- [ ] Include source and artifact identity and repeatable scoped results.

[INPUT POINTERS]
Tier 0 docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md
Tier 1 docs/policies/security-policy.md, docs/policies/quality-gates.md
Tier 2 docs/index.md, deliverables/user/REQ-20261212-ATS-009.md, deliverables/agent/WI-20261212-ATS-{001,020,021,024,028,029,030,031,032,033,034,035}-evidence-pack.md, scripts/deployment/backup/{b2_native,b2_rehearsal,successor,daily_native}, WI036–040 evidence and build/WI-20261212-ATS-036/b2-daily.zip


[OUTPUT CONTRACT]
Use create-wi-evidence-pack. Write deliverables/user/WI-20261212-ATS-042-summary.md in Korean and deliverables/agent/WI-20261212-ATS-042-evidence-pack.md in English. Handoff deliverables/agent/WI-20261212-ATS-042-handoff.md.

[TRACEABILITY REQUIREMENTS]
Identify changed paths, commands, test counts, previous failures, evidence, rollback and limits. Use only fresh build/WI-20261212-ATS-042 for local outputs.
