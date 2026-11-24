# Sales download period enforcement

2026-11-24 KST. Local synthetic verification for [REQ](../user/REQ-20261124-ATS-003.md) per [handoff](WI-20261124-ATS-006-handoff.md). [User result](../user/WI-20261124-ATS-006-summary.md).

[DownloadService](../../src/main/java/com/atstudio/atstudio/service/DownloadService.java) now checks the member subscription for repeats as well as first downloads. Existing repository tests status and inclusive expiry, and the service also checks inclusive start using the same Seoul date. The first-download branch continues to enforce daily quota and insert history and UUID once. No catalog, database schema or billing change. The existing history bulk UI requests the same byte-serving endpoint separately for each file and handles denied membership.

[Sales workflow](../../src/test/java/com/atstudio/atstudio/security/SalesPublicationBoundaryIntegrationTest.java) seeds H2 and synthetic audio, authenticates users, verifies real file responses and ownership, repeats on the last cancelled day with quota exhausted, denies after expiry, retains the original certificate, rejects a future-start renewal, then starts a current period through the subscription domain method. The original bytes and UUID return with unchanged history/license counts; no external transaction. This supersedes only the previous expired-file characterization. [Unit expectations](../../src/test/java/com/atstudio/atstudio/service/DownloadServiceTest.java) continue to verify no repeat counter, UUID or history operations.

Final isolated command (the init script redirects Gradle build output only):

```powershell
.\gradlew.bat --offline --console=plain -I build/WI-20261124-ATS-006/isolated.gradle test --tests '*SalesPublicationBoundaryIntegrationTest' --tests '*ListeningPilotWorkflowIntegrationTest' --tests '*Download*Test' --tests '*PilotAccessTest' --tests '*LicenseServiceTest' --tests '*RetainedHistoryStorageIntegrationTest' --tests '*TrackControllerTest'
```

Final build successful in 79s. XML under build/WI-20261124-ATS-006/gradle/test-results/test: track controller 36, pilot workflow 2, sales workflow 1, download concurrency contract 3, download unit 11, license unit 7, pilot access 7, retained history 22. **89 passed, zero failures, errors or skips.** Earlier narrower run (31 cases) overlaps this result. This verifies synthetic paid periods, not a real checkout, phone or production DB. Rollback would revert the service and corresponding test expectations together; no runtime rollback or data migration executed.
