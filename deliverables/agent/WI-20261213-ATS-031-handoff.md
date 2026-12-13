[WI HEADER]
WI ID: WI-20261213-ATS-031
REQ: REQ-20261213-ATS-004
Agent: re
Depends On: 20261213 WI001–020 local work
Blocks: -

[WI SUMMARY]
Keep STEP4 rehearsal work usable after STEP6 correction. Produce a reproducible *offline-only* successor to WI019 lab.zip under build/WI-20261213-ATS-031/ without altering previous scripts or packages. Verify new build/WI-20261213-ATS-029/SHA256SUMS 6c576385fe333a59d43a96a49856732e620c1b41d1fa0f596c06b0393fb661f1 and exact B2 JAR bb81652fbfc09fecc6a142a6bc54742f1b8786a5f8506254b22c24e209eb42f2 vs original WI020 JAR (only PlaylistService.class). Start from byte-verified WI019 ZIP and WI007 fixture. Reproduce all pin dependencies in an isolated copy with only deterministic artifact bytes and necessary size/hash changes. Preserve all constraints, trip on drift, no unpinned changes, no execution of host operations, no broad substitutions or editing registered hashes. Validate new pack and offline render, malformed and tamper rejection. Keep prior b2-daily input opaque, making clear this does NOT update the scheduled operational backup runner. Include regeneration tool in scripts/validation/verify_b2_wi031.py if possible, otherwise under own scratch. Distinguish remaining production backup tie-ins in evidence. No VPS, operations, installation, external or credential work.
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
Use create-wi-evidence-pack. Write deliverables/user/WI-20261213-ATS-031-summary.md in Korean and deliverables/agent/WI-20261213-ATS-031-evidence-pack.md in English. Handoff deliverables/agent/WI-20261213-ATS-031-handoff.md.

[TRACEABILITY REQUIREMENTS]
Identify changed paths, commands, test counts, previous failures, evidence, rollback and limits. Use only fresh build/WI-20261213-ATS-031 for local outputs.
