[WI HEADER]
WI ID: WI-20261212-ATS-033
REQ: REQ-20261212-ATS-007
Agent: re
Depends On: -
Blocks: 034

[WI SUMMARY]
Prepare repeatable local preflight for an isolated B2 Linux rehearsal. Implement scripts/deployment/backup/b2_rehearsal/calendar_check.py and test_calendar_check.py. Derive a consistent preview directly from the verified WI031 ZIP and actual B2 renderer, agreeing with old PC receipt dates, verification schedule and proxy aliases. No trial arm, real keys or installation. Reject stale preview, dates and schema/limit mismatches. Include per-date KST checks and shifted calendar.
Keep historical records, WI031 worker and keys immutable. Local synthetic inputs only, no actual VPS, cloud, installation, activation, credentials, external sends or costs, no Git mutations. No production data or live configuration intake.

[ACCEPTANCE CRITERIA]
- [ ] Exercise positive and negative cases against current source and WI031 identity. Reject mismatched or missing evidence. Distinguish synthetic results from native execution.
- [ ] Use only disposable directories or fresh build/WI-20261212-ATS-033 files, bounded checks, no new dependencies. Keep all outputs sanitized and check cleanup.
- [ ] Report verification commands and scope with no claim of deployment.

[INPUT POINTERS]
Tier 0 docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md
Tier 1 docs/policies/security-policy.md, docs/policies/quality-gates.md
Tier 2 docs/index.md, deliverables/user/REQ-20261212-ATS-007.md, deliverables/agent/WI-20261212-ATS-{001,020,021,024,028,029,030,031}-evidence-pack.md, scripts/deployment/backup/{b2_native,successor,full_restore_prep}, scripts/deployment/b2_nginx.py, build/WI-20261212-ATS-031/b2-daily.zip


[OUTPUT CONTRACT]
Use create-wi-evidence-pack. English deliverables/agent/WI-20261212-ATS-033-evidence-pack.md and Korean deliverables/user/WI-20261212-ATS-033-summary.md.
[TRACEABILITY REQUIREMENTS]
Record paths, repro commands, hashes, test results and failures, untested areas, rollback and follow-up.
