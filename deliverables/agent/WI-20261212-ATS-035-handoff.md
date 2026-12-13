[WI HEADER]
WI ID: WI-20261212-ATS-035
REQ: REQ-20261212-ATS-007
Agent: qa
Depends On: 032
Blocks: -

[WI SUMMARY]
Prepare repeatable local preflight for an isolated B2 Linux rehearsal. Add a supplemental WI032 synthetic control check for systemctl parsing as part of REQ007. Use the checked original public Ubuntu guest, kernel, initrd and QEMU from the pinned Dec 7 lab, with no network card, fresh transient snapshot, isolated bounded resources. Do not touch any existing private case images or boot them. Exercise read-only host_check on local dummy service names in the disposable guest. Validate real manager output, especially Job, NextElapseUSecRealtime and timer/services states, with bounded, redacted evidence. Expected missing tools and capacity must still hold. Preserve immutable host hashes, report native parse issues back to MA. Use fresh build/WI-20261212-ATS-035 for local temporary VM harness and evidence, no tracked code change. Never run a backup or start the B2 worker.
Keep historical records, WI031 worker and keys immutable. Local synthetic inputs only, no actual VPS, cloud, installation, activation, credentials, external sends or costs, no Git mutations. No production data or live configuration intake.

[ACCEPTANCE CRITERIA]
- [ ] Exercise positive and negative cases against current source and WI031 identity. Reject mismatched or missing evidence. Distinguish synthetic results from native execution.
- [ ] Use only disposable directories or fresh build/WI-20261212-ATS-035 files, bounded checks, no new dependencies. Keep all outputs sanitized and check cleanup.
- [ ] Report verification commands and scope with no claim of deployment.

[INPUT POINTERS]
Tier 0 docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md
Tier 1 docs/policies/security-policy.md, docs/policies/quality-gates.md
Tier 2 docs/index.md, deliverables/user/REQ-20261212-ATS-007.md, deliverables/agent/WI-20261212-ATS-{001,020,021,024,028,029,030,031}-evidence-pack.md, scripts/deployment/backup/{b2_native,successor,full_restore_prep}, scripts/deployment/b2_nginx.py, build/WI-20261212-ATS-031/b2-daily.zip


[OUTPUT CONTRACT]
Use create-wi-evidence-pack. English deliverables/agent/WI-20261212-ATS-035-evidence-pack.md and Korean deliverables/user/WI-20261212-ATS-035-summary.md.
[TRACEABILITY REQUIREMENTS]
Record paths, repro commands, hashes, test results and failures, untested areas, rollback and follow-up.
