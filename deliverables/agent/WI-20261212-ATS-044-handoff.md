[WI HEADER]
WI ID: WI-20261212-ATS-044
REQ: REQ-20261212-ATS-009
Agent: qa-integ
Depends On: -
Blocks: -

[WI SUMMARY]
Local Ubuntu integration exercise for STEP1, synthetic only. Reuse WI035 offline QEMU guest runner snapshot, no NIC, trusted WI035 pins, inputs WI041 b2-daily.zip, b2-witness.zip, host_check.py. Test exact evening package at Linux path in disposable guest. Actual systemd-analyze verify rendered service and timer scheduling, negative unarmed/invalid pins checks, actual OpenSSL signing / verification via synthetic protected Linux witness at 22:51–23:00 guest-only clock if feasible. Never change host clock, no installs on host, no private material exported. Record exact boundaries including negative results. No independent release review, technical guest exercise only. Own build/WI-20261212-ATS-044 plus evidence. Consult WI041 handoff and build/WI-20261212-ATS-035/{check02,guest02}.py.
Constraints: Synthetic local work only for agents. MA alone may use the existing pinned read-only operator for the approved observations. No other remote or network access, private input, real mail, charge, installation, activation, Git writes or production mutation. No changes to historical ZIPs, evidence or live B1 code. Preserve others' changes.

[ACCEPTANCE CRITERIA]
- [ ] Test positive, missing, conflicting and failed cases. Preserve prior evidence. Hold on uncertainty.
- [ ] Redact all outputs. No data deletion or implicit authority. No new dependencies. Separate actual observations from synthetic checks.
- [ ] Include source and artifact identity and repeatable scoped results.

[INPUT POINTERS]
Tier 0 docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md
Tier 1 docs/policies/security-policy.md, docs/policies/quality-gates.md
Tier 2 docs/index.md, deliverables/user/REQ-20261212-ATS-009.md, deliverables/agent/WI-20261212-ATS-{001,020,021,024,028,029,030,031,032,033,034,035}-evidence-pack.md, scripts/deployment/backup/{b2_native,b2_rehearsal,successor,daily_native}, WI036–040 evidence and build/WI-20261212-ATS-036/b2-daily.zip
.agents/skills/react-best-practices/AGENTS.md and docs/standards/frontend-standards.md (stack pointer, no frontend changes)

[OUTPUT CONTRACT]
Use create-wi-evidence-pack. Write deliverables/user/WI-20261212-ATS-044-summary.md in Korean and deliverables/agent/WI-20261212-ATS-044-evidence-pack.md in English. Handoff deliverables/agent/WI-20261212-ATS-044-handoff.md.

[TRACEABILITY REQUIREMENTS]
Identify changed paths, commands, test counts, previous failures, evidence, rollback and limits. Use only fresh build/WI-20261212-ATS-044 for local outputs.
