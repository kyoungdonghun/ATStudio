[WI HEADER]
WI ID: WI-20261213-ATS-024
REQ: REQ-20261213-ATS-004
Agent: cr
Depends On: 20261213 WI021–023
Blocks: -

[WI SUMMARY]
Independently review 021–023 final results against WI020 B2 candidate and STEP6; check that no old artifact or provider is misrepresented, verify WI023 only tests affected and assert correct B2 vs non-B2 labels; inspect any issues, run bounded local verifications as needed. Do not edit product or other agent files. Include truthful pre-launch checklist (final docs, B1 04:00+ preconditions, recovery, TEST, mail, capture, physical phone), evidence and append status/link for 021–025 to REQ004. MA observed 01:20–01:22 public www 308 -> apex 302 -> /tracks 200; no common entry asset with WI020, no VPS SSH; this is not B2. Wait for prior results before final claims. Avoid duplicate tests and secret outputs. Aim 3 min.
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
Use create-wi-evidence-pack. Write deliverables/user/WI-20261213-ATS-024-summary.md in Korean and deliverables/agent/WI-20261213-ATS-024-evidence-pack.md in English. Handoff deliverables/agent/WI-20261213-ATS-024-handoff.md.

[TRACEABILITY REQUIREMENTS]
Identify changed paths, commands, test counts, previous failures, evidence, rollback and limits. Use only fresh build/WI-20261213-ATS-024 for local outputs.
