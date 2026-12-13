[WI HEADER]
WI ID: WI-20261212-ATS-022
REQ: REQ-20261212-ATS-004
Agent: se
Depends On: -
Blocks: 024

[WI SUMMARY]
Use actual restic and MySQL on two disposable instances with synthetic WI012 erasure data, compare all 52 table schemas and rows plus public/private files before replay, exercise independent ledger replay and failure cases.
Keep prior pilot and historical pins intact. Only new local synthetic materials, controlled loopback process isolation, credential-free logs, bounded runtime, no real credentials, existing DB, production or network calls, no scheduled task installation, no provider, git writes, clean or shared-output removal.

[ACCEPTANCE CRITERIA]
- [ ] Test positive and fail-closed paths for the assigned scope with reproducible commands and evidence.
- [ ] Verify fixture isolation and cleanup. Keep non-executed actions and real commissioning needs explicit.

[INPUT POINTERS]
Tier 0 docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md
Tier 1 docs/policies/security-policy.md, docs/policies/quality-gates.md
Tier 2 docs/index.md, deliverables/user/REQ-20261212-ATS-004.md, deliverables/agent/WI-20261212-ATS-001/011/012/014/016/020 evidence packs, WI-20261204-ATS-001, scripts/deployment/backup, scripts/validation/synthetic-full-restore, scripts/deployment/b2_nginx.py, src/main/resources/schema.sql

[OUTPUT CONTRACT]
Korean deliverables/user/WI-20261212-ATS-022-summary.md and English deliverables/agent/WI-20261212-ATS-022-evidence-pack.md using create-wi-evidence-pack.
[TRACEABILITY REQUIREMENTS]
Record code, artifact identities, tests and observed limits, prior evidence, failures and safe rollback. Log folder build/WI-20261212-ATS-022.
