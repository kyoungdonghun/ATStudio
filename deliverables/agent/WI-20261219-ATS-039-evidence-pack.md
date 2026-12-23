# Evidence Pack for WI-20261219-ATS-039

## Summary
Candidate-only rights projection and separately approved refund corrections for REQ-20261219-ATS-014. Local Windows Java 17 worktree on main 2076274 with concurrent WI037 and WI038 changes.

## Scope and DoD
- [x] Bind initial, renewal and paid or zero-difference upgrades to the paid snapshot. Keep the original monthly list price in WI037's sales_payment_period.
- [x] Preserve the original recording, terms and issuance date. Expose the effective end, revocation and replacement time separately. No rights in the D+3 billing retry gap before late approval.
- [x] Require successful linked refund and separate authorized disposition. Keep current billing and rights unchanged for historical corrections. Reject duplicate-charge revocation. Verify rollback and retry without another refund.
- [x] Keep candidate payment and original delivery defaults closed. No B2 setup changes.

## Reference documents
The se handoff under deliverables/agent/WI-20261219-ATS-039-handoff.md supplies Tier 0 core, documentation, development and glossary requirements and Tier 1 security and index pointers per .claude/config/context-injection-rules.json. Tier 2 includes the approved REQ, WI028/030 payment decisions, WI035 regression baseline and subsequent user instruction separating retry from access.

## Evidence pointers
- src/main/java/com/atstudio/atstudio/service/{PeriodGrant,PeriodCorrection,AdminPaymentEntitlementCorrectionService,LicenseEvidence}.java and dto/license/LicenseResponse.java. Optional correction hook and proof fields.
- src/salesCandidate/java/com/atstudio/atstudio/service/SalesPeriodGrant.java. check and bind enforce order boundaries. decision and apply revalidate approved targets before projecting rights.
- SalesLicenseEvidence.java in the same package. grant uses the WI038 hold, record tracks last authorized delivery and history retains the original grant.
- src/salesCandidate/resources/sales-license-evidence.sql. Apply after WI037 sales-order-evidence.sql in a fresh local schema only. No migration or backfill.
- src/salesCandidateTest/java/com/atstudio/atstudio/service/SalesLicenseEvidenceTest.java. Includes synthetic recording, retry, both upgrade prices, revocation, partial shortening, historical protection, duplicate and rollback scenarios.

## Commands and tests
WI039 ran on 2026-12-19 KST. Initial 23 license cases passed. Two later discovery failures were retained as failures. SalesRefundPolicy was missing from the shared output, then SubscriptionRepository was missing and the separate build subtree no longer contained classes. Isolated both build output and Gradle project cache.

```powershell
$init=Join-Path $env:TEMP 'ATS-WI039-20261219-local.gradle'
Set-Content -Encoding utf8 $init "allprojects { layout.buildDirectory.set(new File(System.getProperty('java.io.tmpdir'),'ATS-WI039-20261219-out')) }"
.\gradlew.bat --project-cache-dir "$env:TEMP/ATS-WI039-20261219-cache" -I $init --offline -PsalesCandidate=true test --tests "*SalesLicenseEvidenceTest" --tests "*AdminPaymentEntitlementCorrectionServiceTest" --console=plain
```

At 22:46:50–58 KST the isolated rerun passed 26 license cases and 18 existing admin correction cases, zero failures, errors or skips. JUnit XML in %TEMP%/ATS-WI039-20261219-out/test-results/test. No aggregate addition to concurrent suite totals.

## Risks and rollback
H2 MySQL mode, mock infrastructure and service tests only. No real delivery, provider, production, HTTP or MySQL assertions from this WI. The last delivery timestamp represents authorization in the service transaction, not client receipt. Approval and execution of upgrade-refund allocations remain blocked pending policy. No automatic grant reconstruction, publication enforcement, mail or UI changes. Discard the isolated database and candidate output and restore only WI039 source hunks in coordination with WI037 and WI038. Preserve unrelated work, B2 and all historical records.
