[WI HEADER]
WI ID: WI-20261213-ATS-016
REQ: REQ-20261213-ATS-003
Agent: cr
Depends On: 20261213 WI012,014 and later WI015,017,018 for their respective reviews
Blocks: -

[WI SUMMARY]
Narrow WI010 compatibility adjustment for loopback-only inspection without additional address families permitted with tests and new pins in WI015.
Include WI017 entry and units with tests in review after that WI finishes. Reference WI018 evidence on MySQL. Verify latest reviewed changes in combination if fixes are necessary. Include WI017-018 in REQ003 status references.
Independent local safety and functionality review of WI012 Nginx, WI014 B2 enrollment, WI015 phases after available. Check WI009/010 integration, clocks, no activation, rollback boundaries, hashes and rejection of fake or stale data. Fix verified issues only in WI012/014/015 code with tests, record superseding evidence. No host, live data, enrollment, or public actions. Include in REQ003 final status references for WI009-016 and MA recheck of WI020 153-file pinned candidate, 43→52 schema (15 unchanged, read-only JAR initialized), WI048 bridge 8/8 synthetic, WI006/9. No external claims. Aim 4 min.
Constraints: Synthetic local work only for agents. MA alone may use the existing pinned read-only operator for the approved observations. Only local synthetic TLS on 127.0.0.1 ephemeral ports or memory BIO permitted. No remote, private input, real mail, charge, installation, activation, Git writes or production mutation. No changes to historical ZIPs, evidence or live B1 code. Preserve others' changes.

[ACCEPTANCE CRITERIA]
- [ ] Test positive, missing, conflicting and failed cases. Preserve prior evidence. Hold on uncertainty.
- [ ] Redact all outputs. No data deletion or implicit authority. No new dependencies. Separate actual observations from synthetic checks.
- [ ] Include source and artifact identity and repeatable scoped results.

[INPUT POINTERS]
Tier 0 docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md
Tier 1 docs/policies/security-policy.md, docs/policies/quality-gates.md
Tier 2 20261213 WI004-008 evidence and REQ002, docs/index.md, deliverables/user/REQ-20261213-ATS-003.md, deliverables/agent/WI-20261212-ATS-{001,020,021,024,028,029,030,031,032,033,034,035}-evidence-pack.md, scripts/deployment/backup/{b2_native,b2_rehearsal,successor,daily_native}, 20261213 WI001–003 and scripts/deployment/backup/b2_link, WI036–049 handoffs, evidence and summaries, docs/standards/evidence-pack-standard.md, docs/policies/access-control-policy.md, docs/templates/eval-report-template.md, build/WI-20261212-ATS-04{1,2,3}/ and scripts/deployment/backup/{b1_final,b2_evening,b2_evening_pc} and build/WI-20261212-ATS-036/b2-daily.zip


[OUTPUT CONTRACT]
Use create-wi-evidence-pack. Write deliverables/user/WI-20261213-ATS-016-summary.md in Korean and deliverables/agent/WI-20261213-ATS-016-evidence-pack.md in English. Handoff deliverables/agent/WI-20261213-ATS-016-handoff.md.

[TRACEABILITY REQUIREMENTS]
Identify changed paths, commands, test counts, previous failures, evidence, rollback and limits. Use only fresh build/WI-20261213-ATS-016 for local outputs.
