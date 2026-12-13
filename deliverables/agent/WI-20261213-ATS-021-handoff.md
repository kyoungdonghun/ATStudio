[WI HEADER]
WI ID: WI-20261213-ATS-021
REQ: REQ-20261213-ATS-004
Agent: qa-integ
Depends On: 20261213 WI001–020 local work
Blocks: -

[WI SUMMARY]
Rehearse B2 STEP 6 all four PC/mobile viewport x monthly/annual signup to withdrawal & rejoin combinations using prior WI-20261212-ATS-014 Spring fixture and Chrome, synthetic only. Reuse unchanged WI020 candidate frontend or WI013 byte-identical. Verify server class identity. Capture clean desktop and mobile main and useful sanitized public pages via existing flow; no secrets/tokens/authenticated personal data or synthetic identifiers exported. Save originals as local-preview evidence, not real deployment. NO edits to previous scripts or app. Work under build/WI-20261213-ATS-021 only, isolated outputs even if earlier scripts hardcode old path. Use dedicated ports 19412/19413; avoid conflicts, use existing safe cleanup. Use local helpers in build not modifying prior evidence. Report observations, concrete blockers. Prioritize first pair and screenshots. No external network. Target 6 min.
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
Use create-wi-evidence-pack. Write deliverables/user/WI-20261213-ATS-021-summary.md in Korean and deliverables/agent/WI-20261213-ATS-021-evidence-pack.md in English. Handoff deliverables/agent/WI-20261213-ATS-021-handoff.md.

[TRACEABILITY REQUIREMENTS]
Identify changed paths, commands, test counts, previous failures, evidence, rollback and limits. Use only fresh build/WI-20261213-ATS-021 for local outputs.
