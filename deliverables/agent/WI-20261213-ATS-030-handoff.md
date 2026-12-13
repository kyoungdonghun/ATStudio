[WI HEADER]
WI ID: WI-20261213-ATS-030
REQ: REQ-20261213-ATS-004
Agent: qa-integ
Depends On: 20261213 WI001–020 local work
Blocks: -

[WI SUMMARY]
STEP6 after correcting returning subscribers in WI028, recheck anonymous real JAR + temporary MySQL behavior of WI022 using the new JAR only and old UI. Use a new, expressly synthetic local harness in build/WI-20261213-ATS-030. Wait for MA pin of WI028 new JAR. Validate original archive with original seal first, use reviewed new JAR matching exact new hash inside disposable scratch only with independent verification and unchanged verified other fixture inputs, preserving isolation, no weakening original deployed or local checks. Verify 52 tables, media and deny checks, PC/mobile browser playback search details and cleanup. No edits to previous code, seal, build or operating deployment tools. Explicitly separate this test from a resealed real VPS payload. Report concise results and runtime limits.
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
Use create-wi-evidence-pack. Write deliverables/user/WI-20261213-ATS-030-summary.md in Korean and deliverables/agent/WI-20261213-ATS-030-evidence-pack.md in English. Handoff deliverables/agent/WI-20261213-ATS-030-handoff.md.

[TRACEABILITY REQUIREMENTS]
Identify changed paths, commands, test counts, previous failures, evidence, rollback and limits. Use only fresh build/WI-20261213-ATS-030 for local outputs.
