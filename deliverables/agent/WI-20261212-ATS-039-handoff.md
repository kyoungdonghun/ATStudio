[WI HEADER]
WI ID: WI-20261212-ATS-039
REQ: REQ-20261212-ATS-008
Agent: qa-integ
Depends On: 036, 037, 038
Blocks: -

[WI SUMMARY]
Conduct independent local integration review and tests of WI036, WI037 and WI038. Verify the exact final WI036 ZIP, protection of 14+1, and seven successive receipt exports through the new Windows monitor, including publication deadlines, offline backlog, signed failure or conflicting/missing receipt, changed historic set and failure to release. Use synthetic fixtures and an isolated temporary store, no production input. Check the new WI037 preflight rendering against actual WI036 bytes and WI032 source when available. Preserve WI031 and earlier evidence. Write reproducible isolated tests in scripts/deployment/backup/b2_integration/ or build/WI-20261212-ATS-039. Report findings early to MA and coordinate patches with responsible agents, retest final artifacts. Cover independent witness and deployment limits. Reference deliverables/agent/WI-20261212-ATS-{036,037,038}-handoff.md and corresponding sources in scripts/deployment/backup/{b2_cutover,b2_pc,b2_preflight}.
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
Use create-wi-evidence-pack. Write deliverables/user/WI-20261212-ATS-039-summary.md in Korean and deliverables/agent/WI-20261212-ATS-039-evidence-pack.md in English. Handoff deliverables/agent/WI-20261212-ATS-039-handoff.md.

[TRACEABILITY REQUIREMENTS]
Identify changed paths, commands, test counts, previous failures, evidence, rollback and limits. Use only fresh build/WI-20261212-ATS-039 for local outputs.
