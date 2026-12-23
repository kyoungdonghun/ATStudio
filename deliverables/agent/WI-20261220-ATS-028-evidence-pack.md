# WI-20261220-ATS-028 · Sales release HOLD

## Summary and scope

2026-12-20 KST. SE, Windows local main 2076274 with prior uncommitted work. [REQ](../user/REQ-20261220-ATS-010.md), [handoff](WI-20261220-ATS-028-handoff.md), [integration design](WI-20261220-ATS-027-evidence-pack.md). Completed the offline executable and focused tests. Business mode, production admission, migration and operational provider work remain outside this task.

## Reference documents

| Tier | Inputs |
|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md |
| 1 | docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md |
| 2 | docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md, docs/index.md, prior WI024 and WI027, build.gradle and src/ |

## Evidence pointers

- [Gradle](../../build.gradle) selects the variant, verifies archive contents and isolates intermediate outputs. It includes the six domain beans from src/salesCandidate/java (SalesOrderEvidence, SalesPeriodGrant, SalesRefundPolicy, SalesLicenseEvidence, PurchaseConsentController and SalesRefundController), three sales DDLs and the release marker, excluding the preview initializer and maintenance sources.
- [SalesDomain](../../src/main/java/com/atstudio/atstudio/config/SalesDomain.java) checks exclusive markers for the six changed conditions and [payment verification](../../src/main/java/com/atstudio/atstudio/service/payment/provider/recurring/TossBillingProvider.java). [Ordinary main](../../src/main/java/com/atstudio/atstudio/AtStudioApplication.java) rejects the release marker.
- [SalesRelease](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesRelease.java) binds loopback 18083 only. Packaged identity and TEST HOLD marker required. No Spring business context, jobs, DB, provider or operational configuration is loaded. The response is a maintenance-only DTO. Other paths return 503.
- [Tests](../../src/salesReleaseTest/java/com/atstudio/atstudio/config/SalesReleaseTest.java) run the HTTP handler on disposable loopback and stop it in finally.

## Commands, output and tests

A generation command initially failed to parse before writing sources. The task was therefore absent. The corrected generation completed before building.

~~~powershell
$env:ATS_SALES_RELEASE_ID='ats-local-20261220'
.\gradlew.bat --offline -PsalesRelease=true prepareSalesRelease
.\gradlew.bat --offline -PsalesRelease=true test --tests '*SalesReleaseTest'
.\gradlew.bat --offline -PsalesCandidate=true test --tests '*SalesCandidateTest' --tests '*SalesChargeVerificationTest'
~~~

All three builds succeeded. The JAR under build/libs ending in -sales-release.jar had SHA-256 9243DFE6DAE8079DC67BD333792DB5279E9D5025DB15DC3B85732808EC2877C7. The release tests passed 10/10, the candidate 42/42 and charge verification 22/22. Adding each of -Pb2Test=true, -PsalesCandidate=true and -PsalesPaymentMode=live to the release help task produced the expected configuration failure. Tracked scoped git diff --check passed with Windows line-ending warnings.

## Risks and rollback

Only HOLD is available. Packaged domain presence does not verify future bean wiring. Verify the full restricted initialization contract and database before enabling any business context. The MA handles packaged integration separately. No credentials, remote actions, installed schedules or deployment changes. To withdraw, retire the new files and reverse only this task's Gradle, condition, provider and main-entry edits. Preserve existing edits. No blocked successor.
