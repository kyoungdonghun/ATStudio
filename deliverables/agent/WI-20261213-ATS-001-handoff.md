[WI HEADER]
WI ID: WI-20261213-ATS-001
REQ: REQ-20261213-ATS-001
Agent: pg
Depends On: 20261212 WI045–049
Blocks: -

[WI SUMMARY]
signer_bridge.py + test_signer_bridge.py + SIGNER.md. Build actual Linux independent signer adapter using latest approved mirror with external head pin and WI047/03 signer, history, single use, safe output. Verify on offline local no-NIC QEMU using WI049 harness if feasible. No persistent installation. New files only scripts/deployment/backup/b2_link/ plus own docs/build. Same directory import by module name. Use WI046 and WI047/03. Contract: PC receives issue(day: date)->tuple[bytes,bytes] via local signer command stdin day.isoformat() ASCII plus LF stdout exactly canonical JSON bytes + LF + 64 raw signature bytes; failure nonzero no raw error. PC uses from secure_link import Client, Client(first:date, context:ssl.SSLContext) with deposit(day,pair), readback(day)->pair|None using fixed atmusic.co.kr HTTPS port 443 and separate path, stdlib. No production auth or setup. Coordinate interfaces directly.
Constraints: Synthetic local work only for agents. MA alone may use the existing pinned read-only operator for the approved observations. Only local synthetic TLS on 127.0.0.1 ephemeral ports or memory BIO permitted. No remote, private input, real mail, charge, installation, activation, Git writes or production mutation. No changes to historical ZIPs, evidence or live B1 code. Preserve others' changes.

[ACCEPTANCE CRITERIA]
- [ ] Test positive, missing, conflicting and failed cases. Preserve prior evidence. Hold on uncertainty.
- [ ] Redact all outputs. No data deletion or implicit authority. No new dependencies. Separate actual observations from synthetic checks.
- [ ] Include source and artifact identity and repeatable scoped results.

[INPUT POINTERS]
Tier 0 docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md
Tier 1 docs/policies/security-policy.md, docs/policies/quality-gates.md
Tier 2 docs/index.md, deliverables/user/REQ-20261213-ATS-001.md, deliverables/agent/WI-20261212-ATS-{001,020,021,024,028,029,030,031,032,033,034,035}-evidence-pack.md, scripts/deployment/backup/{b2_native,b2_rehearsal,successor,daily_native}, WI036–049 handoffs, evidence and summaries, docs/standards/evidence-pack-standard.md, docs/policies/access-control-policy.md, docs/templates/eval-report-template.md, build/WI-20261212-ATS-04{1,2,3}/ and scripts/deployment/backup/{b1_final,b2_evening,b2_evening_pc} and build/WI-20261212-ATS-036/b2-daily.zip


[OUTPUT CONTRACT]
Use create-wi-evidence-pack. Write deliverables/user/WI-20261213-ATS-001-summary.md in Korean and deliverables/agent/WI-20261213-ATS-001-evidence-pack.md in English. Handoff deliverables/agent/WI-20261213-ATS-001-handoff.md.

[TRACEABILITY REQUIREMENTS]
Identify changed paths, commands, test counts, previous failures, evidence, rollback and limits. Use only fresh build/WI-20261213-ATS-001 for local outputs.
