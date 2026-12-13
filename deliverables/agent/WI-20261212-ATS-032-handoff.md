[WI HEADER]
WI ID: WI-20261212-ATS-032
REQ: REQ-20261212-ATS-007
Agent: se
Depends On: -
Blocks: 034

[WI SUMMARY]
Prepare repeatable local preflight for an isolated B2 Linux rehearsal. Implement scripts/deployment/backup/b2_rehearsal/host_check.py and test_host_check.py, a bounded Linux read-only readiness check for isolated rehearsal, importable and runnable without existing apps, secrets, writes, network calls or privilege changes. Validate prerequisites such as systemd/cgroup controller and resource availability, isolated Python dependencies, rehearsal isolation conflicts, return redacted output; synthetic positive/blocked evidence. No change to WI031.
Keep historical records, WI031 worker and keys immutable. Local synthetic inputs only, no actual VPS, cloud, installation, activation, credentials, external sends or costs, no Git mutations. No production data or live configuration intake.

[ACCEPTANCE CRITERIA]
- [ ] Exercise positive and negative cases against current source and WI031 identity. Reject mismatched or missing evidence. Distinguish synthetic results from native execution.
- [ ] Use only disposable directories or fresh build/WI-20261212-ATS-032 files, bounded checks, no new dependencies. Keep all outputs sanitized and check cleanup.
- [ ] Report verification commands and scope with no claim of deployment.

[INPUT POINTERS]
Tier 0 docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md
Tier 1 docs/policies/security-policy.md, docs/policies/quality-gates.md
Tier 2 docs/index.md, deliverables/user/REQ-20261212-ATS-007.md, deliverables/agent/WI-20261212-ATS-{001,020,021,024,028,029,030,031}-evidence-pack.md, scripts/deployment/backup/{b2_native,successor,full_restore_prep}, scripts/deployment/b2_nginx.py, build/WI-20261212-ATS-031/b2-daily.zip
.agents/skills/react-best-practices/AGENTS.md (stack pointer only, no frontend modifications)

[OUTPUT CONTRACT]
Use create-wi-evidence-pack. English deliverables/agent/WI-20261212-ATS-032-evidence-pack.md and Korean deliverables/user/WI-20261212-ATS-032-summary.md.
[TRACEABILITY REQUIREMENTS]
Record paths, repro commands, hashes, test results and failures, untested areas, rollback and follow-up.
