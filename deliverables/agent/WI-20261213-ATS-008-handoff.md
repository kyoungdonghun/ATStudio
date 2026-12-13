[WI HEADER]
WI ID: WI-20261213-ATS-008
REQ: REQ-20261213-ATS-002
Agent: sa
Depends On: 20261213 WI001–003
Blocks: -

[WI SUMMARY]
Reconcile host-side requirements for 52-table WI007 synthetic lab. Prepare a verified fail-closed Linux host isolation adapter for WI007 using existing full_restore_prep native containment, not old 43-table input. Coordinate contract directly with payload4 now. Preserve all time, runtime, resources, locks, B1 protection, synthetic-only separation, no live input or connections. Dry-run/test exclusively local, safe non-arming functions only, document remaining dependencies. No blind patches to old tooling or privilege expansion. New paths scripts/deployment/backup/b2_field_host/ only. Wire only what can be safely verified on PC. Include requirements for subsequent independent review.
Constraints: Synthetic local work only for agents. MA alone may use the existing pinned read-only operator for the approved observations. Only local synthetic TLS on 127.0.0.1 ephemeral ports or memory BIO permitted. No remote, private input, real mail, charge, installation, activation, Git writes or production mutation. No changes to historical ZIPs, evidence or live B1 code. Preserve others' changes.

[ACCEPTANCE CRITERIA]
- [ ] Test positive, missing, conflicting and failed cases. Preserve prior evidence. Hold on uncertainty.
- [ ] Redact all outputs. No data deletion or implicit authority. No new dependencies. Separate actual observations from synthetic checks.
- [ ] Include source and artifact identity and repeatable scoped results.

[INPUT POINTERS]
Tier 0 docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md
Tier 1 docs/policies/security-policy.md, docs/policies/quality-gates.md
Tier 2 docs/index.md, deliverables/user/REQ-20261213-ATS-002.md, deliverables/agent/WI-20261212-ATS-{001,020,021,024,028,029,030,031,032,033,034,035}-evidence-pack.md, scripts/deployment/backup/{b2_native,b2_rehearsal,successor,daily_native}, 20261213 WI001–003 and scripts/deployment/backup/b2_link, WI036–049 handoffs, evidence and summaries, docs/standards/evidence-pack-standard.md, docs/policies/access-control-policy.md, docs/templates/eval-report-template.md, build/WI-20261212-ATS-04{1,2,3}/ and scripts/deployment/backup/{b1_final,b2_evening,b2_evening_pc} and build/WI-20261212-ATS-036/b2-daily.zip


[OUTPUT CONTRACT]
Use create-wi-evidence-pack. Write deliverables/user/WI-20261213-ATS-008-summary.md in Korean and deliverables/agent/WI-20261213-ATS-008-evidence-pack.md in English. Handoff deliverables/agent/WI-20261213-ATS-008-handoff.md.

[TRACEABILITY REQUIREMENTS]
Identify changed paths, commands, test counts, previous failures, evidence, rollback and limits. Use only fresh build/WI-20261213-ATS-008 for local outputs.
