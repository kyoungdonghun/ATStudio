# Evidence Pack WI-20261219-ATS-045

## Summary

Local Windows, 2026-12-19 KST, se, main 2076274 plus shared changes, approved REQ-20261219-ATS-016. Corrected candidate billing notices and added isolated regression checks.

## Scope / DoD Check

- Retry language previously implied paid access for three extra days. The initial decline and stop notices now distinguish the inclusive paid day from the D+3 ceiling and at most three attempts including the first. Ambiguous outcomes remain outside the decline path.
- Paid renewal recovery and paid upgrade receipts use the approval date in Seoul. The original renewal anchor and the unchanged upgrade end date govern expiry.
- Cancellation, price refusal, confirmed stop, original refund, duplicate return and entitlement correction are separate outcomes. No B2 access, membership, recipient routing, contact, scheduler configuration or send authorization changes.

## Reference Documents

Handoff WI-20261219-ATS-045, se implementation and tests under .claude/config/context-injection-rules.json. Tier 0 core principles, development and documentation standards, glossary. Tier 1 security and quality policies and docs/index.md. Tier 2 REQ016, WI028, WI030 and WI037–042, docs/design/payment-refund-receipt-settlement-policy.md, docs/ui and the main and candidate source and test trees.

## Evidence Pointers

Under src/main/java/com/atstudio/atstudio/service/ the changed files are

- BillingNotices.java and PaymentCommandTransactionService.java for the KST approval binding, confirmed refusal, final stop at claim or authorization and retry ceiling. RecurringRenewalService.java uses the same candidate guide for legacy fallback. SubscriptionScheduler.java captures a missed failed renewal before suspension clears the retry marker.
- UserSubscriptionService.java and BillingAgreementCleanupTransactionService.java select candidate cancellation terms. PricingConsentService.java retains one request snapshot for capture and dispatch comparison, makes charge conditional and identifies the current paid end on decision.
- PaymentRefundTransactionService.java selects the candidate receipt. BillingNotices.refund describes the receipt-day calculation with purchase-time monthly list price, completed months, used extras and prior returns once, floor zero and later usage review. A separate duplicate keeps original access. The annual formula excludes upgrades.
- Inspected unchanged AdminPaymentEntitlementCorrectionService.java lines 238–260. Only a current-order correction can publish a pass change. RenewalNoticeService rechecks due date, price and consent at dispatch. BillingMailOutbox retains fingerprint handling and recipient checks.
- src/salesCandidateTest/java/com/atstudio/atstudio/service/SalesBillingNoticeTest.java covers date rollover, paid upgrades and late renewals, cancellation vs stopped, trial separation, annual and duplicate refunds and conditional price copy.

## Commands & Outputs

Isolate Gradle output by setting layout.buildDirectory to %TEMP%/ATS-WI045-local-out in a temporary allprojects init script. From the repository root run

```powershell
.\gradlew.bat --offline -I "$env:TEMP/ATS-WI045-local.gradle" --project-cache-dir "$env:TEMP/ATS-WI045-cache" "-PsalesCandidate=true" test --tests '*SalesBillingNoticeTest' --tests '*B2BillingNoticeTest' --tests '*RecurringRenewalServiceTest' --tests '*BillingMailOutboxIntegrationTest' --tests '*SalesOrderEvidenceIntegrationTest' --tests '*AdminPaymentEntitlementCorrectionServiceTest' --tests '*SubscriptionSchedulerTest'
```

## Tests

The first run passed 101 tests. After adding duplicate and price-stop coverage plus explicit annual deductions, the final run passed 102 tests with no failures, errors or skips. The counts overlap. XML under %TEMP%/ATS-WI045-local-out/test-results/test.

## Risks / Rollback

Local synthetic tests only. Historical correction filtering and final stop dispatch wiring were also reviewed in source. No end-to-end delivery, provider, operational database, production scheduler or inbox verification. Retain pending and historical records. To withdraw, isolate the WI045 hunks in the listed files and remove the new test only, preserving concurrent policy changes and candidate safeguards.

