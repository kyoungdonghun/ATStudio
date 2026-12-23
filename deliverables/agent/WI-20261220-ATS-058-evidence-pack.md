# Evidence Pack · WI-20261220-ATS-058

## Summary

On 2026-12-20 KST, se assembled the local opt-in JOURNEY release for [REQ-019](../user/REQ-20261220-ATS-019.md) on Windows main 2076274 with working changes.

## Scope / DoD Check

- [x] Keep prior modes separate and pin the new manifest and identity.
- [x] Reuse registration, displayed-document consent, verification, payment handling, outbox, entitlement, downloads and license logic.
- [x] Bound the exercise to synthetic input and run focused tests. See WI-060 and WI-061 for the separate runtime results.

## Reference Documents (Tier 0-2)

[Injected packet](WI-20261220-ATS-058-handoff.md) via .claude/config/context-injection-rules.json. Tier 0 core, development, documentation, glossary and frontend standards. Tier 1 quality gates, security, access control and versioning. Tier 2 index, eval template and React guidance. Prior results WI-054 through WI-057.

## Evidence Pointers

- [Gradle](../../build.gradle) separates the journey output and route resource. [SalesRelease](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesRelease.java) selects the explicit journey argument. Default startup remains HOLD.
- [SalesJourney](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesJourney.java) configures loopback SMTP and fake billing, enables billing events without dispatch, gates registration and requires the fixed original digest for the buyer's payment and download requests.
- [RestrictedSales](../../src/salesRelease/java/com/atstudio/atstudio/config/RestrictedSales.java) retains receipt, schema, ownership and storage checks while accepting one additional synthetic buyer in this release. [IntegratedRoutes](../../src/salesRelease/java/com/atstudio/atstudio/config/IntegratedRoutes.java) pins [129 routes](../../src/salesRelease/resources/journey-routes.txt).
- [SalesJourneyTest](../../src/salesReleaseTest/java/com/atstudio/atstudio/config/SalesJourneyTest.java) checks role exclusion, opt-in mode, synthetic declaration and provider confinement.

## Commands & Outputs

Set ATS_SALES_RELEASE_ID to ats-local-14-20261220 for these child commands only.

    .\gradlew.bat --offline -PsalesRelease=true --max-workers=3 bootJar
    .\gradlew.bat --offline -PsalesRelease=true --max-workers=3 test --tests '*SalesJourneyTest' --tests '*IntegratedRoutesTest' --tests '*RestrictedSalesTest' --tests '*SalesReleaseTest' --tests '*IntegratedAttachmentPolicyTest' --tests '*SalesRecordingTest'

Both succeeded. build/sales-journey-java/libs JAR SHA-256 949e426a5272a272dce7cbee06a9fbd0502e5c133cd614512ec969b9787bf779.

## Tests

39 passed with no failures, errors or skips. 4 journey, 5 integrated routing, 16 restricted, 10 release, 2 attachment and 2 recording tests.

## Risks / Rollback

Use only with the isolated fixture and the two owned mock listeners. No live customer registration, real file distribution, remote provider delivery or scheduler verification. Stop the isolated child and dispose of its synthetic database to end the exercise. No live deployment or backup changes.
