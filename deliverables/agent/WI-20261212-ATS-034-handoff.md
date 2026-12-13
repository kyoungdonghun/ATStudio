[WI HEADER]
WI ID: WI-20261212-ATS-034
REQ: REQ-20261212-ATS-007
Agent: qa-integ
Depends On: 032, 033
Blocks: -

[WI SUMMARY]
Prepare repeatable local preflight for an isolated B2 Linux rehearsal. Combine the WI032 and WI033 implementations after their joint 20-test pass. Create scripts/deployment/backup/b2_rehearsal/prepare.py, test_prepare.py, README.md and a deterministic local transfer bundle under build/WI-20261212-ATS-034. Include only the pinned unarmed WI031 worker ZIP, WI032 standalone host_check and a hash inventory in the bundle. Keep the example calendar local and separate. Cross-check the example, WI020/031 identities, invocation and failure cases. Verify both preceding work item reports before closing REQ007 with evidence and a short operator checklist.
Keep historical records, WI031 worker and keys immutable. Local synthetic inputs only, no actual VPS, cloud, installation, activation, credentials, external sends or costs, no Git mutations. No production data or live configuration intake.

[ACCEPTANCE CRITERIA]
- [ ] Exercise positive and negative cases against current source and WI031 identity. Reject mismatched or missing evidence. Distinguish synthetic results from native execution.
- [ ] Use only disposable directories or fresh build/WI-20261212-ATS-034 files, bounded checks, no new dependencies. Keep all outputs sanitized and check cleanup.
- [ ] Report verification commands and scope with no claim of deployment.

[INPUT POINTERS]
Tier 0 docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md
Tier 1 docs/policies/security-policy.md, docs/policies/quality-gates.md
Tier 2 docs/index.md, deliverables/user/REQ-20261212-ATS-007.md, deliverables/agent/WI-20261212-ATS-{001,020,021,024,028,029,030,031}-evidence-pack.md, scripts/deployment/backup/{b2_native,successor,full_restore_prep}, scripts/deployment/b2_nginx.py, build/WI-20261212-ATS-031/b2-daily.zip


[OUTPUT CONTRACT]
Use create-wi-evidence-pack. English deliverables/agent/WI-20261212-ATS-034-evidence-pack.md and Korean deliverables/user/WI-20261212-ATS-034-summary.md.
[TRACEABILITY REQUIREMENTS]
Record paths, repro commands, hashes, test results and failures, untested areas, rollback and follow-up.
