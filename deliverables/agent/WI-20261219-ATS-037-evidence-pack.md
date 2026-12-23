# Evidence Pack: WI-20261219-ATS-037

## Summary

On local main 2076274 plus the working tree, se linked sales candidate payment periods to grants and separated the retry window from paid access. REQ-20261219-ATS-014, 2026-12-19 KST.

## Scope / DoD Check

- [x] Use offset-bearing approval evidence for first purchase. Keep the prior quote price and consent. Preserve unresolved approvals for reconciliation.
- [x] Roll monthly dates successively, including Jan 31 to Feb 28 to Mar 28. Anchor recovery at D and let WI039 restrict the effective grant to the actual approval day.
- [x] Limit confirmed declines to three total attempts through D+3. No service extension. A later user decision supersedes WI028 and WI030 on grace.
- [x] Check paid and zero-price upgrades, cancellation during retry, expiry and unknown outcomes. No backfill of historical consents.

## Reference Documents (Tier 0-2)

| Tier | Document | Reason |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | MA handoff context, Java and reporting rules |
| 1 | docs/policies/security-policy.md, docs/index.md | Scope pointers from WI037, no external access |
| 2 | REQ-20261219-ATS-014, WI028, WI030, WI034 summaries, WI037 handoff | Approved local scope, checkout and lifecycle |

Routing followed the se handoff and .claude/config/context-injection-rules.json tier references. No operational evidence was obtained.

## Evidence Pointers

- src/main/java/com/atstudio/atstudio/service/OrderEvidence.java and src/salesCandidate/java/com/atstudio/atstudio/service/SalesOrderEvidence.java, approvalDay, checkChange and bindPeriod. Initial purchases copy the accepted snapshot. Renewals and changes use the applicable catalog price for the period. No fabricated renewal checkbox.
- src/salesCandidate/resources/sales-order-evidence.sql, sales_payment_period. The local confirmation timestamp is distinct from original provider approval. A selected zero-price upgrade has no provider approval or payment.
- PaymentCommandTransactionService, claimRenewal, authorizeRenewalProviderCall, recordRenewalProviderFailure and finalize methods. WI038 PaymentHold and WI039 PeriodGrant run through candidate evidence.
- UserSubscriptionService, planSubscriptionChange and selfCancel. Active billing retries remain cancellable after access ends.
- BillingAgreementRepository.findSalesDueRenewalIDs and RecurringRenewalService, candidate-only scan. UserSubscriptionRepository.findExpiredOwnerIds and SubscriptionScheduler.expireSalesSubscriptions use agreement then period locks. The worker retains unresolved state without moving the paid end date.
- src/salesCandidateTest/java/com/atstudio/atstudio/service/SalesOrderEvidenceIntegrationTest.java.

## Commands & Outputs

Reproduce independently with `./gradlew.bat --offline -PsalesCandidate=true test --tests '*SalesOrderEvidenceIntegrationTest'`. The first isolated build failed during test compilation when main class files disappeared amid concurrent Gradle activity (build/wi037.log). The retry used separate project cache and output paths plus a test source filter for this class and BillingAgreementCommandIntegrationTestSupport.

## Tests

`./gradlew.bat --offline --project-cache-dir build/wi037-cache -I build/wi037b.init.gradle -PsalesCandidate=true test --tests '*SalesOrderEvidenceIntegrationTest' --max-workers=2` passed first 25 and then 27 cases after adding overnight recovery and paid upgrade. Final JUnit XML under build/wi037b/test-results/test reports 27 tests, zero failures, errors or skips. Synthetic H2 in MySQL mode, fake provider, no operational scheduler. The overnight fixture shifts the synthetic quote and consent timestamps during the fake charge. Retry cases reset synthetic period dates and invoke command and expiry methods directly. They do not establish real elapsed time or provider behavior.

## Risks / Rollback

- The H2 slice supplies WI039 grants. WI038 hold behavior requires separate verification. No real provider, transaction, notice, operational data, deployment, backup or git writes. B2 has no candidate evidence bean. No B2 runtime test in this WI.
- Missing or conflicting approval dates require reconciliation. Price and rights revisions for subsequent changes rely on the effective catalog. The synthetic tests do not cover simultaneous operator price edits or full cross-worker races.
- Keep delivery closed. Phase ⑥ must remove legacy service grace language in RecurringRenewalService.notifyRenewalFailure and BillingNotices, and distinguish retry dates from access and actual resumption.
- For local rollback discard only the isolated fixture, omit the sales candidate build switch and review this WI's source hunks with WI038 and WI039. Preserve existing evidence and unrelated work.
