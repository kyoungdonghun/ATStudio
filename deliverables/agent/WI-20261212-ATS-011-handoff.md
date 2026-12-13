# WI-20261212-ATS-011
REQ: REQ-20261212-ATS-002
Agent: se
Depends On: -
Blocks: 014,015

## WI summary
Own B2 enrollment, current acceptance and access checks. Marker-only, existing consent text hashes, strict declarations, idempotency, optional marketing independent. Validate explicit prior grant roster with original end/usage and no payments, exclude others and admins. Never infer trial membership from role/email/id ranges. No new grants. Handle legacy JWT, refresh and login as well as direct API and downloads, closed/new user, public evidence and admin boundaries. Own schema.sql, additive B2 SQL and UserService hooks, relay schema and hook decisions promptly. Add ADR for B2 data provenance, privacy and rollback. Test fabricated accounts only.

## Acceptance criteria
- [ ] Follow user-authorized B2-only requirements and WI010 acceptance rows. Use B2 classifier marker only. Shared contract: B2 trial member table b2_trial_members with user_id BIGINT PK, trial_key CHAR(36) unique random UUID per enrollment, source (PILOT or SIGNUP), closing_at nullable DATETIME(6) plus 011 acceptance and grant metadata. No unscoped cascade. 011 owns SQL, registers new trial transactionally, 012 owns com.atstudio.atstudio.service.B2TrialErasureService with public void withdraw(Long userId) after password validation by 011 and any required safety guards. Agree any adjustment directly. 011 and 013 coordinate GET /api/users/me with trialConsentRequired Boolean plus POST /api/users/me/trial-consent using registration consent fields and current policy hashes. Authenticated pending protected requests return 403 with distinct TRIAL_CONSENT_REQUIRED signal. No global weakening. Reuse existing endpoints and UI. No assumption that review drafts are final.
- [ ] Local synthetic data only, no live DB, remote services, credentials, real sends, payments, deployments, Git writes or destructive cleanup outside isolated fixtures. Preserve existing uncommitted work and build/WI-20261212-ATS-007. Never run clean.
- [ ] Bounded reads and reasonable lock scope. Test affected paths and negative cases. No new dependencies, no personal data in logs. Document outstanding coverage.

## Input pointers
Tier 0 docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md
Tier 1 docs/policies/security-policy.md, docs/policies/quality-gates.md
Tier 2 docs/index.md, deliverables/user/REQ-20261212-ATS-002.md, deliverables/agent/WI-20261212-ATS-010-evidence-pack.md, WI004 and WI008 records, .agents/skills/react-best-practices/AGENTS.md, src/main/resources/schema.sql, src/main/java/com/atstudio/atstudio, frontend/src

## Output contract and traceability
deliverables/user/WI-20261212-ATS-011-summary.md in Korean and deliverables/agent/WI-20261212-ATS-011-evidence-pack.md in English via create-wi-evidence-pack. Record scope, files, commands, real results, exclusions, issues and rollback. Keep previous evidence unchanged.
