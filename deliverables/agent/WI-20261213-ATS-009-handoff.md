[WI HEADER]
WI ID: WI-20261213-ATS-009
REQ: REQ-20261213-ATS-003
Agent: se
Depends On: 20261213 WI001–008
Blocks: -

[WI SUMMARY]
Implement the missing native resource ownership lifecycle behind WI008 control for one isolated B2 synthetic rehearsal. Reuse full_restore_prep native code, preserve existing locks/windows, secure ownership, confinement and bounded cleanup on failures. Use scripts/deployment/backup/b2_field_host/ (new files only, no edits to historical pins). Only dry and simulated tests locally, never invoke live operations. Interface with WI010 /root/linux10 to allow a separate DB phase. Focus on working implementation, avoid proliferating gates. Deliver concise tested work in ~6 minutes.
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
Use create-wi-evidence-pack. Write deliverables/user/WI-20261213-ATS-009-summary.md in Korean and deliverables/agent/WI-20261213-ATS-009-evidence-pack.md in English. Handoff deliverables/agent/WI-20261213-ATS-009-handoff.md.

[TRACEABILITY REQUIREMENTS]
Identify changed paths, commands, test counts, previous failures, evidence, rollback and limits. Use only fresh build/WI-20261213-ATS-009 for local outputs.
