[WI HEADER]
WI ID: WI-20261213-ATS-018
REQ: REQ-20261213-ATS-003
Agent: qa-integ
Depends On: 20261213 WI014
Blocks: -

[WI SUMMARY]
Verify PilotMaintenance.runOnce (WI014) with an isolated MySQL 8 and real JPA using the packaged WI020 JAR classpath if feasible or reuse WI011 ConsentIntegrationTest fixture through a disposable separate Gradle project/init script. Verify original 30 grants retained pending consent, unchanged usage, replay prevention and fail closed on transaction breaks. Windows loopback-only synthetic fresh database from scripts/validation/synthetic-full-restore/windows_roundtrip.py, use existing resources offline. No remote, sensitive data, live calls, code changes to app/rehearsal or original artifacts. Own new scripts/deployment/b2_enrollment_mysql/ only. No Gradle clean; all test outputs in separate build/WI-20261213-ATS-018 area. No concurrent rewrite of WI014 - alert MA if any flaw. Aim ~5 min.
Constraints: Synthetic local work only for agents. MA alone may use the existing pinned read-only operator for the approved observations. Only local synthetic TLS on 127.0.0.1 ephemeral ports or memory BIO permitted. No remote, private input, real mail, charge, installation, activation, Git writes or production mutation. No changes to historical ZIPs, evidence or live B1 code. Preserve others' changes.

[ACCEPTANCE CRITERIA]
- [ ] Test positive, missing, conflicting and failed cases. Preserve prior evidence. Hold on uncertainty.
- [ ] Redact all outputs. No data deletion or implicit authority. No new dependencies. Separate actual observations from synthetic checks.
- [ ] Include source and artifact identity and repeatable scoped results.

[INPUT POINTERS]
Tier 0 docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md
Tier 1 docs/policies/security-policy.md, docs/policies/quality-gates.md
Tier 2 20261213 WI004-008 evidence and REQ002, docs/index.md, deliverables/user/REQ-20261213-ATS-003.md, deliverables/agent/WI-20261212-ATS-{001,020,021,024,028,029,030,031,032,033,034,035}-evidence-pack.md, scripts/deployment/backup/{b2_native,b2_rehearsal,successor,daily_native}, 20261213 WI001–003 and scripts/deployment/backup/b2_link, WI036–049 handoffs, evidence and summaries, docs/standards/evidence-pack-standard.md, docs/policies/access-control-policy.md, docs/templates/eval-report-template.md, build/WI-20261212-ATS-04{1,2,3}/ and scripts/deployment/backup/{b1_final,b2_evening,b2_evening_pc} and build/WI-20261212-ATS-036/b2-daily.zip
.agents/skills/react-best-practices/AGENTS.md and docs/standards/frontend-standards.md (stack pointer, no frontend changes)

[OUTPUT CONTRACT]
Use create-wi-evidence-pack. Write deliverables/user/WI-20261213-ATS-018-summary.md in Korean and deliverables/agent/WI-20261213-ATS-018-evidence-pack.md in English. Handoff deliverables/agent/WI-20261213-ATS-018-handoff.md.

[TRACEABILITY REQUIREMENTS]
Identify changed paths, commands, test counts, previous failures, evidence, rollback and limits. Use only fresh build/WI-20261213-ATS-018 for local outputs.
