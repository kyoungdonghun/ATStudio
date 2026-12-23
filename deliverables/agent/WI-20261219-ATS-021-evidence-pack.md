# Evidence Pack · WI-20261219-ATS-021

## Summary

2026-12-19 KST, se, Windows local main 2076274 plus scoped changes. Executable-only local sales preview with separate original-download control. Production remains on hold.

## Scope / DoD Check

- [x] Distinct candidate archive and early guards, no B2 or ordinary runtime changes.
- [x] Download denial before controller execution, synthetic switch and range checks.
- [x] Local build and focused regression. No deployment, provider, operational data or schedule changes.

## Reference Documents

The [handoff](WI-20261219-ATS-021-handoff.md) records context injection. Tier 0 uses core principles, development, documentation and glossary standards. Tier 1 uses project security and quality policies. Tier 2 includes docs/index.md and the UI routes, [approved scope](../user/REQ-20261219-ATS-009.md), [017](../user/WI-20261219-ATS-017-summary.md), [020](../user/WI-20261219-ATS-020-summary.md), [B2 hold · public summary](../../docs/registry/git-checkpoint-20261223.md#december-13-b2-restrictions) and the dated release instructions identified in the handoff.

## Evidence Pointers

- `build.gradle`, `src/salesCandidate/resources/atstudio-sales-candidate`, `src/salesCandidate/java/com/atstudio/atstudio/config/SalesCandidate.java`. Candidate-only Gradle sources, distinct Start-Class and archive marker, no FixedTrack221. Early Spring initializer validates settings and registers a WebMvcConfigurer singleton. The interceptor reads the resolved MVC mapping before controller invocation. Session POSTs and track batch are allowlisted. Payment reads, email confirmation and other mutations remain closed. Download GET is a separate explicit opt-in. HEAD remains closed.
- `src/salesCandidateTest/java/com/atstudio/atstudio/config/SalesCandidateTest.java`. Synthetic servlet context, actual initializer and MVC discovery, real track controller with mock services, sentinel mutation endpoints. The tests prove interceptor behavior and delegation on opt-in. Existing controller and service tests supply separate authorization and entitlement checks.

## Commands & Outputs

PowerShell synthetic preflight and focused suite

```powershell
"APP_CONSENT_POLICY_BIND_AT_SIGNUP=true" | .\gradlew.bat --offline -PsalesCandidate=true bootJar test --tests "*SalesCandidateTest" --tests "*B2TestReleaseTest" --tests "*DownloadServiceTest" --tests "*TrackControllerTest"
```

Preflight reported PASS and production HOLD. Final local `build/libs/ATStudio-0.0.1-SNAPSHOT-sales-candidate.jar` SHA-256 `e95e14787e6adeeca5dcf5fa340764e02345621698945b82490454e1ea5c8757`. Use only the packaged entry point. Plain jar, bootRun and bootTestRun are excluded as candidate execution paths. B2 and ordinary bootJar were compiled into disposable destinations using a temporary Gradle init script to preserve existing archives. Both start AtStudioApplication without sales classes or sales marker. B2 retains its marker and excludes 221 classes. Untracked 221 sources remain a risk for ordinary builds.

Runtime prerequisites for a future isolated exercise include a clean environment, server.address 127.0.0.1, server.port 18082, spring.datasource.url matching jdbc:mysql://127.0.0.1:PORT/atstudio_sales_candidate without options, a synthetic MySQL schema, SQL init never, Hibernate validate, dedicated fixture media roots and disposable DB, JWT and billing-encryption credentials. Provide app.consent.policy.bind-at-signup true and nonblank terms-of-service-text, privacy-collection-and-use-text and marketing-text under that prefix. Keep background tasks and audio worker false. Use SMTP 127.0.0.1 port 1025 without credentials, external delivery, notification jobs or provider keys. No acceptance, prod, production, listening, pilot, bootstrap or capture mode. Keep app.sales.downloads-enabled absent or false. A synthetic opt-in never opens the independent proxy or browser holds. Use isolation and no egress for any future rehearsal.

## Tests

19 candidate, 27 B2 release, 36 track controller and 11 download service tests passed with zero skips. Two blocked original GETs never invoked the mock. Opt-in delegated GET while preserving mutation denial. Range bytes 1–2 returned 206 and expected bytes. Invalid mixed B2, live payment mode, false consent and bootRun failed separately. A child JVM with sanitized environment and invalid bind refused startup before Hikari or Tomcat logs.

The initial archive check rejected Spring's relocated factories resource. Replaced it with an explicit executable Start-Class and verified the manifest. An initial opt-in test returned 400 when standalone MVC tried to bind the principal as a form. Replaced that harness with an MVC application context and principal argument resolver. Rechecked the isolated test and the combined suite.

## Risks / Rollback

No real activation or successful full application launch against a MySQL fixture is claimed. Keep sales disabled. Independently review before any broader integration. Roll back locally by dropping only the candidate files and scoped build changes. B2 and operational backups require no rollback.
