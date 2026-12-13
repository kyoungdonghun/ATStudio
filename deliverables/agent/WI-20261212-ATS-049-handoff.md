[WI HEADER]
WI ID: WI-20261212-ATS-049
REQ: REQ-20261212-ATS-010
Agent: re
Depends On: 047
Blocks: -

[WI SUMMARY]
Additional Linux regression for revised worker following 047. Prepare offline QEMU run reusing verified WI044/035 harness incl local no-NIC snapshot, single guest, synthetic credentials. Verify real worker/signer and Linux systemd date checks, unarmed protections. Only use revised artifacts after 047 releases final hashes, pin them before run and coordinate with MA. New local files only build/WI-20261212-ATS-049, summaries, evidence. No launches on host beyond the established isolated local QEMU harness.
Constraints: Synthetic local work only for agents. MA alone may use the existing pinned read-only operator for the approved observations. No remote or network access; local memory BIO or isolated socketpair solely for same-machine synthetic TLS checks permitted, private input, real mail, charge, installation, activation, Git writes or production mutation. No changes to historical ZIPs, evidence or live B1 code. Preserve others' changes.

[ACCEPTANCE CRITERIA]
- [ ] Test positive, missing, conflicting and failed cases. Preserve prior evidence. Hold on uncertainty.
- [ ] Redact all outputs. No data deletion or implicit authority. No new dependencies. Separate actual observations from synthetic checks.
- [ ] Include source and artifact identity and repeatable scoped results.

[INPUT POINTERS]
Tier 0 docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md
Tier 1 docs/policies/security-policy.md, docs/policies/quality-gates.md
Tier 2 docs/index.md, deliverables/user/REQ-20261212-ATS-010.md, deliverables/agent/WI-20261212-ATS-{001,020,021,024,028,029,030,031,032,033,034,035}-evidence-pack.md, scripts/deployment/backup/{b2_native,b2_rehearsal,successor,daily_native}, WI036–047 handoffs, evidence and summaries, docs/standards/evidence-pack-standard.md, docs/policies/access-control-policy.md, docs/templates/eval-report-template.md, build/WI-20261212-ATS-04{1,2,3}/ and scripts/deployment/backup/{b1_final,b2_evening,b2_evening_pc} and build/WI-20261212-ATS-036/b2-daily.zip


[OUTPUT CONTRACT]
Use create-wi-evidence-pack. Write deliverables/user/WI-20261212-ATS-049-summary.md in Korean and deliverables/agent/WI-20261212-ATS-049-evidence-pack.md in English. Handoff deliverables/agent/WI-20261212-ATS-049-handoff.md.

[TRACEABILITY REQUIREMENTS]
Identify changed paths, commands, test counts, previous failures, evidence, rollback and limits. Use only fresh build/WI-20261212-ATS-049 for local outputs.
