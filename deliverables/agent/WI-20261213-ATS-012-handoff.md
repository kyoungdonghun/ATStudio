[WI HEADER]
WI ID: WI-20261213-ATS-012
REQ: REQ-20261213-ATS-003
Agent: qa-integ
Depends On: 20261213 WI001–008
Blocks: -

[WI SUMMARY]
Integrate reviewed B2 Nginx candidate with additive B2 evening receipt routes from b2_evening_pc/prepare.preview. New scripts/deployment/b2_transition_nginx.py and test_b2_transition_nginx.py only plus evidence/summary. No edits to original b2_nginx.py and old routes, no live IP/secret, preserve strict pins and ACL. Match with WI047/03, WI046 and WI020. Test rejection, regression, all exact paths/dates/no links to private signing channel, preserve recovery semantics. Check remaining cutover issues. Local only, aim ~3 min.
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
Use create-wi-evidence-pack. Write deliverables/user/WI-20261213-ATS-012-summary.md in Korean and deliverables/agent/WI-20261213-ATS-012-evidence-pack.md in English. Handoff deliverables/agent/WI-20261213-ATS-012-handoff.md.

[TRACEABILITY REQUIREMENTS]
Identify changed paths, commands, test counts, previous failures, evidence, rollback and limits. Use only fresh build/WI-20261213-ATS-012 for local outputs.
