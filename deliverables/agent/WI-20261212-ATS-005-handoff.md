# WI-20261212-ATS-005
REQ: REQ-20261212-ATS-001
Agent: se
Depends On: WI-20261212-ATS-001 and WI-20261212-ATS-003 route inventory
Blocks: WI-20261212-ATS-004 VPS cutover only

## WI summary
Prepare a local, standalone candidate for B2 Nginx routing. Retain the working pilot, TLS, alias, upload/stream controls, cache behavior and private receipt access. Use existing templates and local fixtures. No server action, publication, credential reading, data changes, new service or spending.

## Acceptance criteria
- [ ] Root and B2 deep links reach the SPA, including direct visits to verification and billing return routes. API, static misses and private files cannot fall back to the SPA. Do not expose test controllers or private endpoints.
- [ ] Preserve rate limits, TLS, www, ACME, no-cache shell, immutable versioned assets and signed monitor paths with operator-only protections. Keep private deployed values out of tracked files. Reject unsafe or ambiguous configuration when reusing a fragment.
- [ ] Provide runnable local checks, explicitly separate template inspection from native validation and record rollback. No load test.

## Input pointers
Tier 0 docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md
Tier 1 docs/policies/security-policy.md, docs/policies/quality-gates.md
Tier 2 docs/index.md, deliverables/user/REQ-20261212-ATS-001.md, deploy/single-vps/nginx, scripts/deployment/backup/daily_native/install.py, frontend/src, .agents/skills/react-best-practices/AGENTS.md

## Output contract
User-facing deliverables/user/WI-20261212-ATS-005-summary.md and agent-facing deliverables/agent/WI-20261212-ATS-005-evidence-pack.md. Include paths, reproduction, result, open constraints and rollback.
