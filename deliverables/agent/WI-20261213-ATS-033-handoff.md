[WI HEADER]
WI ID: WI-20261213-ATS-033
REQ: REQ-20261213-ATS-004
Agent: re
Depends On: 20261213 WI001–020 local work
Blocks: -

[WI SUMMARY]
STEP6 final local compatibility correction for changed B2 JAR. Original WI047/03 unarmed nightly worker requires an old JAR pin. Prepare only a separate, deterministic, unarmed successor under build/WI-20261213-ATS-033. Use a small offline reproduction script scripts/deployment/backup/b2_evening/release_029.py and focused offline tests. Independently pin original WI047/03 b2-daily.zip, b2-witness.zip and evening_host_check.py against the documented receipts. Validate WI029 manifest 6c576385fe333a59d43a96a49856732e620c1b41d1fa0f596c06b0393fb661f1 and new JAR bb81652fbfc09fecc6a142a6bc54742f1b8786a5f8506254b22c24e209eb42f2. Permit exactly the JAR_SHA line in b2_observe.py and derived worker archive digest in probe, update derived size if needed, retain identical signer, preserve all gates, versions, clocks, private-input and approval requirements. No other operational change, no changing old artifacts or scripts. Check candidate and pin mismatch handling, inspect PC links and note remaining integration dependencies. Run synthetic isolated worker tests if possible, no external, no real schedules, no signing/arming or installation. Report artifacts quickly and distinguish from WI031 synthetic rehearsal that carries the OLD unarmed backup ZIP as an opaque fixture only.
Constraints: Synthetic local work only for agents. MA alone may use the existing pinned read-only operator for the approved observations. Only synthetic loopback hosts (no external services), staged copies and test-only data. Use preinstalled offline Chrome/Playwright where necessary. No remote, private input, real mail, charge, installation, activation, Git writes or production mutation. No changes to historical ZIPs, evidence or live B1 code. Preserve others' changes.

[ACCEPTANCE CRITERIA]
- [ ] Test positive, missing, conflicting and failed cases. Preserve prior evidence. Hold on uncertainty.
- [ ] Redact all outputs. No data deletion or implicit authority. No new dependencies. Separate actual observations from synthetic checks.
- [ ] Include source and artifact identity and repeatable scoped results.

[INPUT POINTERS]
Tier 0 docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md
Tier 1 docs/policies/security-policy.md, docs/policies/quality-gates.md
Tier 2 docs/ui, docs/design, docs/templates, docs/standards/frontend-standards.md and .agents/skills/react-best-practices/AGENTS.md, 20261212 WI001-020, 20261213 WI004-020 evidence and REQ002, docs/index.md, deliverables/user/REQ-20261213-ATS-004.md, deliverables/agent/WI-20261212-ATS-{001,020,021,024,028,029,030,031,032,033,034,035}-evidence-pack.md, scripts/deployment/backup/{b2_native,b2_rehearsal,successor,daily_native}, 20261213 WI001–003 and scripts/deployment/backup/b2_link, WI036–049 handoffs, evidence and summaries, docs/standards/evidence-pack-standard.md, docs/policies/access-control-policy.md, docs/templates/eval-report-template.md, build/WI-20261212-ATS-04{1,2,3}/ and scripts/deployment/backup/{b1_final,b2_evening,b2_evening_pc} and build/WI-20261212-ATS-036/b2-daily.zip


[OUTPUT CONTRACT]
Use create-wi-evidence-pack. Write deliverables/user/WI-20261213-ATS-033-summary.md in Korean and deliverables/agent/WI-20261213-ATS-033-evidence-pack.md in English. Handoff deliverables/agent/WI-20261213-ATS-033-handoff.md.

[TRACEABILITY REQUIREMENTS]
Identify changed paths, commands, test counts, previous failures, evidence, rollback and limits. Use only fresh build/WI-20261213-ATS-033 for local outputs.
