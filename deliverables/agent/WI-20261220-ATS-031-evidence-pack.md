# Evidence Pack: WI-20261220-ATS-031

## Summary
2026-12-20 KST. SE, local Windows, main 2076274 plus uncommitted changes. [REQ](../user/REQ-20261220-ATS-011.md) and [handoff](WI-20261220-ATS-031-handoff.md).

## Scope and DoD
- [x] Keep TEST HOLD by default, provide a separate explicit loopback-only Spring rehearsal entry.
- [x] Validate the migration receipt and synthetic operator / participant pair before serving.
- [x] Restrict MVC methods to session, catalog, recording confirmation, order preparation, consent and refund preview. Block provider confirmation, registration, downloads, upload and background work.
- [x] Exercise recording identity and archive guards locally.

## Reference Documents (Tier 0-2)
Handoff injection per .claude/config/context-injection-rules.json, SE. Tier 0 core-principles, development-standards, documentation-standards and glossary. Tier 1 security and quality policies. Tier 2 docs/index.md and WI024-030. Current operational claims are out of scope.

## Evidence pointers
- src/salesRelease/java/com/atstudio/atstudio/config/SalesRelease.java and RestrictedSales.java. Exact --restricted-local boot option, otherwise no-argument HOLD. Selected ATS_11B_ inputs only. Dedicated local MySQL schema and control table, issuer digest compared against external file. New ephemeral JWT and billing encryption keys per process for this disposable fixture only. Local inert billing descriptor, loopback URLs, no provider submission endpoint.
- src/salesRelease/java/com/atstudio/atstudio/service/SalesRecordingController.java and src/salesCandidate/java/com/atstudio/atstudio/service/SalesLicenseEvidence.java. Shared original digest implementation, track lock and immutable registration, active catalog checked before prepare and consent.
- src/salesCandidate/java/com/atstudio/atstudio/controller/SalesRefundController.java. Annual quote wrapped in data.
- src/salesReleaseTest/java/com/atstudio/atstudio/{config/RestrictedSalesTest,service/SalesRecordingTest}.java. H2 and test doubles for registration, request filters and guard failures.

## Reproduction and results
With ATS_SALES_RELEASE_ID=ats-local-11b-20261220 in the child shell, run gradlew.bat --offline -PsalesRelease=true prepareSalesRelease then gradlew.bat --offline -PsalesRelease=true test --tests '*SalesReleaseTest' --tests '*RestrictedSalesTest' --tests '*SalesRecordingTest'. Local build passed. 21/21 passed, no skips. Gradle XML under build/sales-release/test-results/test. Release JAR SHA-256 179edd801205055073f02b6a66e823ccfcabc27bdeb4c0a9845b0a7b05109a4c.

## Limits and rollback
The restricted session is deliberately tied to WI032 synthetic data. It checks digest agreement, not authenticity of arbitrary databases. The test catalog is tiny and hashed synchronously. Design an indexed integrity snapshot before using a larger catalog. No upstream rights verification, charge, mail, paid entitlement, automatic renewal or operator migration was performed here. No scheduler or server change. Stop the isolated Java process, discard only the owned fixture and run the archive without arguments for HOLD. Do not restore a real database from the test fixture.

## Integration addendum from MA, same local JAR
MA ran the assembled JAR and WI032 fixture with a temporary Node forwarding path for Chrome. A mismatched receipt in the same directory stopped startup (exit 1). Both local roles logged in, fetched their own identity and logged out. Original GET and HEAD returned 403, placeholder stream range 206 (not audio quality). Recording member denial 403, missing registration prepare 409, stale generation and wrong hash 409 each. Two identical admin registrations returned 200 with one row, conflicting code 409. Prepare 201, changed database digest blocked consent 409. Missing renewal or fifth agreement returned 400, another role 403. Valid consent twice returned 200 with one row. Confirmation returned 403 and no subscription payment persisted. Synthetic annual Jan 10 to Apr 10 on 999000 produced an admin preview of 699300, member 403, missing use confirmation 400 and zero refunds. These are separate MA observations, not additional JUnit cases.
