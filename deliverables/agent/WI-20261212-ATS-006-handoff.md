# WI-20261212-ATS-006
REQ: REQ-20261212-ATS-001
Agent: se
Depends On: WI-20261212-ATS-002
Blocks: WI-20261212-ATS-004 VPS cutover only

## WI summary
Rehearse the documented retained 43-table to B2 49-table transition locally. Validate schema compatibility and preserved synthetic memberships, catalog and license references. No VPS, private data, existing database, real mail, TEST/LIVE calls or new cost. Use a private disposable loopback MySQL instance with unique workspace directory, process and port. Do not run fresh schema against retained data.

## Acceptance criteria
- [ ] Record source and historical schema, compare the observed shape before applying four existing files in order. Check for partial schema and stop replay.
- [ ] Verify preservation of seeded data and final schema, including enum and audience changes. Compare the current schema definition. Record any drift and recovery procedure.
- [ ] Stop only owned disposable processes. Keep repro steps and sanitized results. No external effects or capacity tests.

## Input pointers
Tier 0 docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md
Tier 1 docs/policies/security-policy.md, docs/policies/quality-gates.md
Tier 2 docs/index.md, deliverables/user/REQ-20261212-ATS-001.md, scripts/database/README.md, src/main/resources/schema.sql, 1649de5:src/main/resources/schema.sql, scripts/database/manual-wi007-billing-mail.sql and manual-wi20261203-*.sql, build/WI-20261212-ATS-006

## Output contract
User-facing deliverables/user/WI-20261212-ATS-006-summary.md and agent-facing deliverables/agent/WI-20261212-ATS-006-evidence-pack.md. Record repro, test environment, scope, limitations and rollback.
