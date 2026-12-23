# Evidence Pack · WI-20261220-ATS-105

## Summary

Local pricing TEST HOLD can invoke one synthetic renewal and check both paid periods before delivery.

## Scope / DoD Check

- [x] Preserve initial purchase checks and guard the renewal path by release and owner.
- [x] Exercise receipt tampering and late approvals, rebuild the pricing JAR and compare class bytes.
- [x] Hand off browser and disposable MySQL checks to WI-106.

## Reference Documents (Tier 0–2)

MA injection per .claude/config/context-injection-rules.json, se, local Java release validation. [REQ](../user/REQ-20261220-ATS-031.md), [handoff](WI-20261220-ATS-105-handoff.md), [summary](../user/WI-20261220-ATS-105-summary.md), [baseline](WI-20261220-ATS-100-evidence-pack.md), [analysis](WI-20261220-ATS-102-evidence-pack.md).

| Tier | References | Use |
| --- | --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md | Scope and terminology |
| 1 | docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md | Local release boundaries |
| 2 | docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md | Evaluation and context |

## Evidence Pointers

2026-12-20 KST, local Windows, se. main 207627434fa350a8908f9d4eb02d1115a9ce9496 plus working files. Release source trees are untracked.

- [RestrictedSales](../../src/salesRelease/java/com/atstudio/atstudio/config/RestrictedSales.java#L71) and lines 270–296. Only the packaged pricing journey with ATS_18_RENEW_ONCE=1 reads a fixed ATS18_RENEW_ONCE LF signal once. Recheck environment, launch receipt, database identity, recording, synthetic owner, sole agreement and order, unchanged price, due date and purchase proof before processDueRenewals. No HTTP route or scheduled worker added.
- [SalesJourney](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesJourney.java#L155) lines 155–324. Match both receipts, order and payment keys, initial consent, replacement link, renewal terms, current pass, approval day and grant. SalesPeriodGrant.bind shortens the original grant by one day for on-time renewal. A late approval starts delivery on the approval day. The decision-only grace window does not grant downloads.
- [SalesJourneyTest](../../src/salesReleaseTest/java/com/atstudio/atstudio/config/SalesJourneyTest.java#L85) lines 85–220. Legacy IDs, signal, malformed original and renewal receipts, wrong keys, amounts, time and frozen price version, second-attempt grant and expiry.

## Commands & Outputs / Tests

    $env:ATS_SALES_RELEASE_ID='ats-local-18-20261220'
    .\gradlew.bat --offline -PsalesRelease=true --max-workers=3 test --tests '*SalesJourneyTest' --console=plain bootJar
    .\gradlew.bat --offline -PsalesRelease=true --max-workers=3 test --tests '*SalesJourneyTest' --tests '*IntegratedRoutesTest' --tests '*RestrictedSalesTest' --tests '*SalesReleaseTest' --tests '*IntegratedAttachmentPolicyTest' --tests '*SalesRecordingTest' --tests '*EmailServiceTest' --tests '*TossBillingProviderTest' --tests '*PaymentCommandTransactionFenceTest' --tests '*BillingAgreementApplicationServiceTest' --tests '*BillingAgreementCleanupProviderExecutorTest' --tests '*LicenseServiceTest' --tests '*PaymentRecoveryReadServiceTest' --tests '*DownloadServiceTest' --tests '*LicenseControllerTest' --tests '*RecurringRenewalCommandIntegrationTest' --console=plain

First compile failed on duplicate test helper. After removal two stale Boolean mocks failed with ClassCastException. Updated both to return Purchase. Focused 19 passed and included in 165 passed across 16 XML suites with zero failures, errors or skips under build/sales-journey18-java/test-results/test. Gradle reported unchecked test operations.

build/sales-journey18-java/libs/ATStudio-0.0.1-SNAPSHOT-sales-release.jar SHA-256 7c41b43f2f786a243c0c60e7c9e91836c9ddfd1aafd957ca6e8ad86ced55c4a5. Python zipfile compared every BOOT-INF/classes/**/*.class relative name and complete byte content with classes/java/main before and after regression. 794 of 794 matched, exact packaged release ID ats-local-18-20261220.

## Risks / Rollback

Only one unchanged STANDARD renewal per disposable fixture. Requires exclusive fixture ownership. No provider, production, scheduler, external mail, backup or migration validation. Do not retry uncertain outcomes. Omit opt-in and discard the isolated test process. To revert source, reverse only the above release and test edits and rebuild offline.

## Follow-ups

[WI-106](WI-20261220-ATS-106-handoff.md) owns browser and SQL evidence. [WI-108](WI-20261220-ATS-108-handoff.md) consolidates. Stage 18 stays on hold.
