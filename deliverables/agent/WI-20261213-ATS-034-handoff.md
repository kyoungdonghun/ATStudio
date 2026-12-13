[WI HEADER]
WI ID: WI-20261213-ATS-034
REQ: REQ-20261213-ATS-004
Agent: qa-integ
Depends On: 20261213 WI001–020 local work
Blocks: -

[WI SUMMARY]
STEP6 last compatibility check. Verify the new WI033 set and WI029 candidate against existing local B1→B2 bridge, PC monitor and synthetic integration safeguards. Do not update registered pins, old scripts or actual ops. Use separately pinned in-memory local harness / private copied test folder with only necessary exact local input paths and digests for WI033 (b2-daily.zip cc63d83eb7a86b4d42e869f83500802a2d0ee67a743e9dad97c3c24672216032, signed witness same as prior, probe 3c97c4bfa0008385b064c3406a48e633684c71f553f75829152e46ad86706985) and WI029 (JAR bb81652fbfc09fecc6a142a6bc54742f1b8786a5f8506254b22c24e209eb42f2 and manifest 6c576385fe333a59d43a96a49856732e620c1b41d1fa0f596c06b0393fb661f1). Prefer reuse scripts/deployment/backup/b2_evening_integration synthetic 8 bridge tests with new worker+probe, validate b1_transition/preflight bridge parity and offline B2 field check artifact compatibility. Close only local gap, never stage or contact a real server, sign anything real, use private data, generate operational deployment payloads or weaken guards. Leave original controls and evidence untouched. Document linkage needed on actual VPS, append WI034 separately to REQ004. Prefer no extra permanent tool, use only scratch and evidence, 2–3min. No further expansion.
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
Use create-wi-evidence-pack. Write deliverables/user/WI-20261213-ATS-034-summary.md in Korean and deliverables/agent/WI-20261213-ATS-034-evidence-pack.md in English. Handoff deliverables/agent/WI-20261213-ATS-034-handoff.md.

[TRACEABILITY REQUIREMENTS]
Identify changed paths, commands, test counts, previous failures, evidence, rollback and limits. Use only fresh build/WI-20261213-ATS-034 for local outputs.
