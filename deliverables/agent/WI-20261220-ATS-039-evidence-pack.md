# Evidence Pack: WI-20261220-ATS-039

## Summary
2026-12-20 KST, se (fixture12), local Windows on main 2076274 with uncommitted candidate changes. Prepared a private Linux synthetic rehearsal and exercised the shared projection on Windows.

## Scope / DoD Check
- [x] Preserve immutable ats-local-11c-20261220 and use its embedded crypto libraries.
- [x] Prepare an isolated MySQL 8.0 process, generated audio, synthetic transfer, restricted Java and nginx smoke checks.
- [x] Focused offline checks. No external services, existing DB, Linux execution, deployment, scheduler or provider activity.

## Reference Documents (Tier 0-2)
Injected via WI-20261220-ATS-039-handoff.md under .claude/config/context-injection-rules.json for se, tiers 0 and 1 with tier 2 context.

| Tier | Document | Reason |
|---|---|---|
|0|docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md|Scope and change discipline|
|1|docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md|Safety and provenance|
|2|docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md, docs/index.md|Reporting context|
|Context|REQ-20261220-ATS-013, WI-20261220-ATS-024 through 037|Prior candidate and limits|

## Evidence Pointers
- scripts/sales_isolation/fixture.py, main and database. Exact CLI, isolated Python and preflight, scrubbed environment, private socket, PID, datadir and version checks. No existing database selection. Managed subprocess lifetime.
- scripts/sales_isolation/fixture.py, provision and smoke. Synthetic admin, buyer, WAV and MP3. Check listener ownership before HTTP, login page bytes, restricted TEST flags, range bytes, profile roles, denied original path and logout.
- scripts/sales_migration/project.py, FFMPEG. Preserve Windows selection and set Linux absolute executable path.
- scripts/sales_isolation/test_fixture.py and deliverables/user/WI-20261220-ATS-039-summary.md.

## Commands & Outputs
- git rev-parse --short HEAD returned 2076274.
- python -B scripts/sales_isolation/test_fixture.py -v passed three checks in 16.387s before two further unit cases were added.
- python -B scripts/sales_isolation/test_fixture.py FixtureTests.test_own_process_cleaned_on_failure FixtureTests.test_stop_before_request_if_owner_changed -v passed two checks in 0.002s.

## Tests
Five distinct checks. Local Windows disposable MySQL exercised the four repository DDL inputs and seed copied to schema, pinned JAR BCrypt, FFmpeg media generation, transfer, receipt, two accounts and one track. Remaining checks cover argument rejection and simulated listeners, cleanup and refusal before HTTP. The Windows test uses the existing Windows isolated adapter and source inputs. It does not run an extracted Linux package.

## Risks / Rollback
An isolated Linux run remains required to confirm native process startup, confinement policy, procfs, nginx and actual HTTP responses. Hold on any failure. The scratch directory and owned children are scoped to the rehearsal. If forcibly interrupted, destroy the disposable isolated environment after confirming its identity. To withdraw preparation, withhold the package and revert only the WI039 fixture, tests and FFmpeg path selection together with corresponding package pin updates. No operational rollback applies.
