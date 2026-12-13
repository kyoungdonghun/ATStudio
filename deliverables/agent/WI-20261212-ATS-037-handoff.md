[WI HEADER]
WI ID: WI-20261212-ATS-037
REQ: REQ-20261212-ATS-008
Agent: re
Depends On: -
Blocks: 039

[WI SUMMARY]
Prepare bounded read-only native B1 change observation for MA under build/WI-20261212-ATS-037, deriving from build/WI-20261212-ATS-001/audit_completed.py and prior approved local evidence. No remote calls by agent. Use existing verified configuration only inside server, no secret values. Check live last verified capture and time, media aggregate path counts and bytes plus modifications relative to backup using local previous evidence where possible, db aggregate safely via server-side read-only SQL if existing authorized mechanism, unresolved journal, app health, current capacity, no operation writes, no restic reads by new code, no real credentials in tests. MA runs WI001 directly. Do not infer absence of change from mtime alone. Provide short reviewed probe with synthetic tests and redacted evidence.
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
Use create-wi-evidence-pack. Write deliverables/user/WI-20261212-ATS-037-summary.md in Korean and deliverables/agent/WI-20261212-ATS-037-evidence-pack.md in English. Handoff deliverables/agent/WI-20261212-ATS-037-handoff.md.

[TRACEABILITY REQUIREMENTS]
Identify changed paths, commands, test counts, previous failures, evidence, rollback and limits. Use only fresh build/WI-20261212-ATS-037 for local outputs.
