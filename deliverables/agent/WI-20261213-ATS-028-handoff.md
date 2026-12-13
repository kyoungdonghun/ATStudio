[WI HEADER]
WI ID: WI-20261213-ATS-028
REQ: REQ-20261213-ATS-004
Agent: se
Depends On: 20261213 WI001–020 local work
Blocks: -

[WI SUMMARY]
STEP6 corrective follow-up to WI026. Preserve SR-72 and prevent the confirmed count overflow on a returning subscriber. Minimal change in PlaylistService.createDefaultPlaylist: if any active playlist for that user already exists (including renamed) do not add any; otherwise create the default, respecting the current payment transaction and lock ordering. No deletion, migration, price, checkout, schema, auth, or unrelated changes. Update inaccurate method comment. Add permanent focused automated regression tests using existing infrastructure incl real repository or clear verification where practical, e.g. test the service and existing payment suite. Reuse WI026 real checkout H2/JPA harness to show before-after 8 cases including full 3 and 10, replays, failures and retained links. Build a new local B2 JAR under build/WI-20261213-ATS-028 only, gradlew.bat --offline -Pb2Test=true with isolated init.gradle & project-cache-dir; never overwrite WI020. Report the JAR path and hash to MA as soon as available. No modification to previously made WIs, release, pinned scripts or unrelated files. Time aim 3-4 min.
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
Use create-wi-evidence-pack. Write deliverables/user/WI-20261213-ATS-028-summary.md in Korean and deliverables/agent/WI-20261213-ATS-028-evidence-pack.md in English. Handoff deliverables/agent/WI-20261213-ATS-028-handoff.md.

[TRACEABILITY REQUIREMENTS]
Identify changed paths, commands, test counts, previous failures, evidence, rollback and limits. Use only fresh build/WI-20261213-ATS-028 for local outputs.
