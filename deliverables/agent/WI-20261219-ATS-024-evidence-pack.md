# Evidence Pack · WI-20261219-ATS-024

## Summary

2026-12-19 KST, independent server review, Windows main `2076274` plus local WI021 and review edits. The corrected sales preview passed the local build, startup and focused checks below. It remains a local preview with payments closed.

## Scope / DoD Check

- [x] Reproduce incorrect packaging selection and unsafe fixture defaults before changing them.
- [x] Retain the B2 and ordinary build identities and the independent offline input check.
- [x] Check synthetic media access, resolved MVC guards, download denial and subscription mutation restrictions.
- [x] Keep live processes, backup schedules, actual media and external providers outside the review.

## Reference Documents

The [handoff](WI-20261219-ATS-024-handoff.md) records the cr context injection. Tier 0 covers core principles, development, documentation and glossary standards. Tier 1 covers security and quality gates. Tier 2 includes docs/index.md, UI and design pointers, [REQ009](../user/REQ-20261219-ATS-009.md), [REQ010](../user/REQ-20261219-ATS-010.md), [WI020](../user/WI-20261219-ATS-020-summary.md), [WI021](WI-20261219-ATS-021-evidence-pack.md), [WI022](WI-20261219-ATS-022-evidence-pack.md), [WI023](WI-20261219-ATS-023-evidence-pack.md) and the B2 checkpoints in the handoff.

## Evidence Pointers

1. The documented `prepareSalesCandidate` invocation previously succeeded without the candidate flag. In disposable output folders this produced the ordinary entry point, including local untracked maintenance classes. With the B2 flag it produced a B2 JAR. Both lack the candidate initializer. Updated `build.gradle` to schedule the guarded archive only when explicitly selected. Updated [the deployment guide](../../scripts/deployment/README.md) to separate the packaging command from the input-only check.
2. `src/main/java/com/atstudio/atstudio/service/storage/LocalStorageService.java` creates its configured roots, which otherwise default to the project's uploads folders. `StorageContinuityGuard.java` can create or acquire a continuity lock before a request. The earlier candidate initializer accepted those defaults and continuity settings. In `src/salesCandidate/java/com/atstudio/atstudio/config/SalesCandidate.java` require explicit, existing, canonical fixture roots in a common subdirectory of the JVM temporary directory and reject continuity or capture paths.
3. The same initializer checks the bound datasource property names, MySQL driver, local port, native JPA overrides, profile and OAuth fields. A direct datasource URL and Hibernate validate alone did not constrain pool catalog, connection setup and native schema settings. Synthetic rejection tests in `src/salesCandidateTest/java/com/atstudio/atstudio/config/SalesCandidateTest.java` initially failed in 13 of 14 added cases. Corrected checks passed all 14, including a positive pool defaults case.

## Commands and outputs

From the repository root in PowerShell

```powershell
'APP_CONSENT_POLICY_BIND_AT_SIGNUP=true' | .\gradlew.bat --offline --no-configuration-cache -PsalesCandidate=true prepareSalesCandidate
.\gradlew.bat --offline --no-configuration-cache -PsalesCandidate=true test --tests '*SalesCandidateTest' --tests '*B2TestReleaseTest' --tests '*DownloadServiceTest' --tests '*TrackControllerTest'
```

The candidate SHA-256 was `faa7bc469d88584645a295bce86f813b2089d6c526a7a8d8df9afea7ed2fc834`. The explicit task produced identical bytes in a disposable directory. Without the flag, with B2 alone, with both flags, and with the candidate flag plus live mode, the task failed and produced zero JARs. Standalone `checkSalesCandidate` passed the synthetic payment-off input and created no JAR. Ordinary and B2 `bootJar` builds in disposable directories started from the expected manifest class and contained no candidate classes. The B2 artifact excluded the one-off maintenance tool.

## Local startup conditions

Use a fresh JVM temporary subfolder with existing `public` and `private` sibling directories. Supply their absolute paths via `APP_STORAGE_PUBLIC_PATH` and `APP_STORAGE_PRIVATE_PATH`, set `APP_STORAGE_REQUIRE_EXPLICIT_ROOTS=true`, and keep continuity and capture paths unset. Use a clean local workspace with dedicated synthetic data, no symlinks or mounted operational paths, no external traffic and no provider keys. This guard cannot prove the origin of files or records supplied by an operator.

Use server address `127.0.0.1` and port `18082`, JDBC URL `jdbc:mysql://127.0.0.1:PORT/atstudio_sales_candidate`, synthetic DB credentials, isolated JWT and billing-encryption material, SQL init never, Hibernate validate and the standard pool options. Keep the original download opt-in absent. Bind synthetic terms, privacy and marketing text as described by WI021. Disable background tasks, audio worker, acceptance, bootstrap, billing, external delivery and campaign dispatch. Use empty SMTP credentials and loopback SMTP port 1025. Do not supply social or payment provider credentials.

## Tests

The local XML reports showed 33 candidate, 27 B2, 36 track controller and 11 download service tests passing, 107 total with zero skips. These include actual MVC registration on a synthetic application context, two blocked original requests with no download-service interaction, an isolated opt-in and HTTP 206 bytes. The opt-in does not open the browser or proxy.

The MA separately confirmed the same JAR with JDK 17 and temporary MySQL 8.0 using synthetic validation fixtures. Administrator and member login and logout, track list and policy metadata succeeded. Guest, member and administrator each received three byte-matched 206 ranges, including start, offset 350000 and end. Authenticated administrator and member original GETs and HEAD returned 403, as did repeated GET with a seeded license. Registration, payment preparation, withdrawal, subscription change and email confirmation attempts were denied. The MA observed no change to license, download history and count, order or deleted-user totals from the attempts, and cleaned the temporary server, DB and fixtures. No production test is inferred.

## Risks / Rollback

Keep release on hold. Local ordinary builds can still include untracked maintenance code from this worktree. Do not distribute that artifact. Use a clean checkout and inspect each release independently. Revert only the reviewed candidate changes if required and keep the prior B2 artifacts in place. No host rollback or backup schedule change is needed.
