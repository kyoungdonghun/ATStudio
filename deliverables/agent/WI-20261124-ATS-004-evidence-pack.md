# WI-20261124-ATS-004 · backend test evidence

Owner RE · 2026-11-24 KST · local HEAD 996d81b. [Handoff](WI-20261124-ATS-004-handoff.md), [approved scope](../user/REQ-20261124-ATS-002.md), [results and release impact](../user/WI-20261124-ATS-004-summary.md).

Added [sales comparison](../../src/test/java/com/atstudio/atstudio/security/SalesPublicationBoundaryIntegrationTest.java). MockMvc, real password/JWT login and application/JPA services use a disposable H2 schema and temporary synthetic audio. A Toss provider spy blocks and counts charge calls. The renewal scanner is called manually with a date after expiry. No agreement is inserted. Source fixtures include two members with a current plan (one active and one within its cancelled term), an unsigned-up-for-plan member and subsequently an expired member. No production or external provider was contacted. Paid access here is seeded, not created through checkout.

**Execution.** Run Gradle offline using an init script setting a disposable project build directory. Raw local reports and the script live under build/WI-20261124-ATS-004. The initial baseline passed, then the final source added a provider-call guard and stronger catalog checks. The counts below are from the final run only.

```powershell
.\gradlew.bat --offline --console=plain -I build/WI-20261124-ATS-004/isolated.gradle test --tests '*SalesPublicationBoundaryIntegrationTest' --tests '*ListeningPilotWorkflowIntegrationTest' --tests '*PilotAccessTest' --tests '*DownloadServiceTest' --tests '*LicenseServiceTest' --tests '*RecurringRenewalServiceTest'
```

The same selectors can be run without the init script using Gradle's normal build directory. Final local Gradle result SUCCESS in 44s. Six JUnit XML suites: sales comparison 1, pilot MockMvc workflow 2, pilot access 7, download service 11, license service 7, renewal service 15. Total 43 passed, 0 failures/errors/skips. This includes the test proving existing sales behavior exposes an unselected active track and allows a prior license holder to fetch it after plan expiry. Passing characterization is evidence of the discrepancy. The pilot test covers revocation, expiry, concurrency, separate owner records and catalog removal. Synthetic memberships without billing agreements generated no provider charge calls and no persisted order or payment when the sales renewal job was exercised. No migrated production ledger, real charge or staging server was tested. Reverting the added test and reports leaves application behavior unchanged.
