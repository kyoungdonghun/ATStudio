[WI HEADER]
WI ID: WI-20261213-ATS-029
REQ: REQ-20261213-ATS-004
Agent: qa-integ
Depends On: 20261213 WI001–020 local work
Blocks: -

[WI SUMMARY]
STEP6 follow-up to 026/028. Prepare an isolated new candidate under build/WI-20261213-ATS-029/candidate and SHA256SUMS without changing any old files. First verify WI020 and its UI inventory, copy the 152 known frontend files and use WI028 B2 JAR (wait for MA pin). Confirm jar zip entry contents identical except PlaylistService.class, B2 marker, all classes, no test/private resources, do not accept silent changes. Re-run focused WI021 supplemental actual browser/Spring/H2 with the new 751 classes and old 152 UI files, STANDARD maxPlaylists=3 and likes + playlists, both PC and emulated mobile, monthly and annual, both combinations if feasible. Use new staging copies of build/WI-20261213-ATS-021/library3.py etc, with known pins, no overwrites, verify listeners shut and no external effects. Verify candidate identities, report independent evidence and caveats. Share new manifest digest ASAP. Prepare now, run only once the verified new JAR is ready. No changes to sources or earlier builds. Do not repoint old deployment tools.
Constraints: Synthetic local work only for agents. MA alone may use the existing pinned read-only operator for the approved observations. Only synthetic loopback hosts (no external services), staged copies and test-only data. Use preinstalled offline Chrome/Playwright where necessary. No remote, private input, real mail, charge, installation, activation, Git writes or production mutation. No changes to historical ZIPs, evidence or live B1 code. Preserve others' changes.

[ACCEPTANCE CRITERIA]
- [ ] Test positive, missing, conflicting and failed cases. Preserve prior evidence. Hold on uncertainty.
- [ ] Redact all outputs. No data deletion or implicit authority. No new dependencies. Separate actual observations from synthetic checks.
- [ ] Include source and artifact identity and repeatable scoped results.

[INPUT POINTERS]
Tier 0 docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md
Tier 1 docs/policies/security-policy.md, docs/policies/quality-gates.md
Tier 2 docs/ui, docs/design, docs/templates, docs/standards/frontend-standards.md and .agents/skills/react-best-practices/AGENTS.md, 20261212 WI001-020, 20261213 WI004-020 evidence and REQ002, docs/index.md, deliverables/user/REQ-20261213-ATS-004.md, deliverables/agent/WI-20261212-ATS-{001,020,021,024,028,029,030,031,032,033,034,035}-evidence-pack.md, scripts/deployment/backup/{b2_native,b2_rehearsal,successor,daily_native}, 20261213 WI001–003 and scripts/deployment/backup/b2_link, WI036–049 handoffs, evidence and summaries, docs/standards/evidence-pack-standard.md, docs/policies/access-control-policy.md, docs/templates/eval-report-template.md, build/WI-20261212-ATS-04{1,2,3}/ and scripts/deployment/backup/{b1_final,b2_evening,b2_evening_pc} and build/WI-20261212-ATS-036/b2-daily.zip
.agents/skills/react-best-practices/AGENTS.md and docs/standards/frontend-standards.md (stack pointer, no frontend changes)

[OUTPUT CONTRACT]
Use create-wi-evidence-pack. Write deliverables/user/WI-20261213-ATS-029-summary.md in Korean and deliverables/agent/WI-20261213-ATS-029-evidence-pack.md in English. Handoff deliverables/agent/WI-20261213-ATS-029-handoff.md.

[TRACEABILITY REQUIREMENTS]
Identify changed paths, commands, test counts, previous failures, evidence, rollback and limits. Use only fresh build/WI-20261213-ATS-029 for local outputs.
