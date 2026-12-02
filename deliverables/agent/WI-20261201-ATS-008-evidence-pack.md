# Evidence Pack · WI-20261201-ATS-008

## Scope and evidence owner

SE recorded the local billing integration on 2026-12-01 KST, Windows, ATStudio main at 1e08b9b plus the shared working tree. [Approved scope](../user/REQ-20261201-ATS-004.md), [handoff and injected standards](WI-20261201-ATS-008-handoff.md), [member-facing details](../user/WI-20261201-ATS-008-summary.md).

## Sources and implementation

- The handoff includes STD-001, STD-002, STD-004, STD-005, the security policy and WI-004/006 account-mail evidence. The locally extracted Korean terms at build/WI-20261025-ATS-010/terms-body.txt, P176–181, P203–204 and P209–221, identify the terms for price changes and refunds. The explicit user decision supersedes the monthly figure in P218. The approved 999,000 − 3 × 99,900 = 699,300 example is illustrative. The monetary refund remains the operator-approved amount in the existing refund order.
- [Payment command finalizer](../../src/main/java/com/atstudio/atstudio/service/PaymentCommandTransactionService.java) publishes on real SUBSCRIBE/UPGRADE/RENEWAL completion. Positive renewals after retry include recovery. Definite initial renewal failure and terminal suspension have separate notices. Ambiguous provider results, registration-only charges and finalized replays emit no monetary confirmation. [Legacy renewal mail](../../src/main/java/com/atstudio/atstudio/service/RecurringRenewalService.java) remains available outside billing mail mode.
- [Member change/cancellation](../../src/main/java/com/atstudio/atstudio/service/UserSubscriptionService.java) and [agreement cancellation](../../src/main/java/com/atstudio/atstudio/service/BillingAgreementCleanupTransactionService.java) observe real state transitions under existing locks. An independent cancellation after reactivation is a new occurrence. The agreement cleanup result is separate from acceptance of cancellation.
- [Refund result](../../src/main/java/com/atstudio/atstudio/service/PaymentRefundTransactionService.java), [post-refund entitlement correction](../../src/main/java/com/atstudio/atstudio/service/AdminPaymentEntitlementCorrectionService.java) and [member-specific administrator corrections](../../src/main/java/com/atstudio/atstudio/service/AdminSubscriptionCorrectionService.java) use distinct events at successful execution. [Notice text](../../src/main/java/com/atstudio/atstudio/service/BillingNotices.java) uses business identifiers and amounts. External keys, internal notes and provider payloads are excluded.
- [Reminder selection](../../src/main/java/com/atstudio/atstudio/repository/BillingAgreementRepository.java), [hourly scan](../../src/main/java/com/atstudio/atstudio/service/RenewalNoticeScheduler.java) and [dispatch revalidation](../../src/main/java/com/atstudio/atstudio/service/RenewalNoticeService.java) share the actual renewal plan and cycle selectors. Snapshot comparison includes owner, agreement, subscription, due date, target plan, cycle and amount. The configured payment clock governs the D-3 calendar. A catalogue-wide price-change endpoint and member price-increase consent ledger are absent. The summary supplies a notice preparation worksheet; no pricing command, broadcaster, financial calculation or new charging authority was added.

## Reproduction and observed results

Run locally with these selectors. H2, mocked or synthetic providers, and isolated relay tests provide the evidence. No cloud, SMTP recipient or Toss account is used by this command.

```powershell
.\gradlew.bat test --offline --tests '*RecurringRenewalCommandIntegrationTest' --tests '*RecurringRenewalServiceTest' --tests '*PaymentCommandTransactionFenceTest' --tests '*UserSubscriptionServiceTest' --tests '*PaymentRefundResilienceIntegrationTest' --tests '*AdminSubscriptionCorrectionServiceTest' --tests '*AdminPaymentEntitlementCorrectionServiceTest' --tests '*BillingMailOutboxIntegrationTest' --tests '*BillingAgreementChargeTimestampIntegrationTest' --tests '*BillingAgreementCancellationTransactionIntegrationTest' --tests '*SubscriptionUpgradeCommandIntegrationTest' --tests '*PaymentReconciliationIncidentServiceTest' --console=plain
```

| Attempt | Actual evidence |
|---|---|
| Initial 7 selectors | 116 tests, 8 failures. The renewal test slice could not start because DownloadService now requires PilotAccess. Added the missing mock and pinned the actual Seoul entitlement date in the historical grace fixture. |
| Expanded 11 selectors | 153 tests, 1 failure. The prior assertion allowed post-expiry licensed re-download. The current [ordinary sales acceptance record](WI-20261124-ATS-014-evidence-pack.md) confirms a 403 after expiry and retention of the existing UUID. Updated the obsolete assertion and verified retained licenses. Runtime access rules are unchanged. |
| 12 selectors, 23:02 KST | 161 tests, zero failed, errored or skipped in Gradle XML. The real upgrade transaction rolls back both payment and outbox entry on a forced local finalization failure. Retry and completed replay persist one payment and one notice. Other checks cover two account owners, pending annual vs monthly D-3, cancellation invalidation, failure/recovery/stop, refund pending/success and registration-only. |
| Follow-up, 23:14 KST | 32/32 across RecurringRenewalCommandIntegrationTest, SubscriptionSchedulerTest, BillingMailOutboxIntegrationTest and PaymentReconciliationIncidentServiceTest. The expiry job emits one terminal notice if downtime exhausts a definitely failed renewal's retry window and the member's subscription expires. It leaves payments and agreements untouched. A restored current reminder can re-enter the queue with fresh text only if previously suppressed before any delivery attempt. A preliminary command placed test selectors after bootJar and exited during Gradle argument parsing. The corrected test command executed all four selectors. |

## Boundaries and rollback

Setting both billing-mail toggles to false disables new business capture and dispatch, restoring the existing renewal failure route. Retain the outbox and prior attempt evidence. Test selectors do not prove an actual inbox, production SQL migration, official Toss TEST or price-increase consent. Externally received messages and provider outcomes belong to WI-009/010.

## December 2 sales checkout, entitlement and notice

At 22:53 KST the WI008 implementer ran the focused command on Windows with local H2 and synthetic audio.

```powershell
.\gradlew.bat test --offline --tests '*SalesCandidateJourneyIntegrationTest' --tests '*PaymentRefundResilienceIntegrationTest' --console=plain
```

Gradle XML reported 1 sales journey and 14 refund cases, all passed with zero skips. The [sales journey](../../src/test/java/com/atstudio/atstudio/security/SalesCandidateJourneyIntegrationTest.java) uses MockMvc signup, email verification, login, prepare and confirm. The paying member's download changed from 403 to the original bytes and produced a license. A separately logged-in member had no grant or license and received 403. The committed notice went from PENDING to ACCEPTED. Repeating confirmation and dispatch produced one charge, one payment and one MIME message to the paying member with the committed order, plan and amount. Cancellation preserved access until paid expiry, after which the saved license was still listed and file access returned 403.

Toss and the final SMTP relay send were mocked. The test exercises the application, transaction, dispatcher and MIME construction. It makes zero external requests. The separate refund suite rechecked confirmed monetary refund capture, including the amount and independently managed entitlement correction. Its event assertion does not prove refund email delivery. This addition changes the local test only. WI009 owns the independent external merchant receipt.

## Isolated same-order sales application

The [private-pipe application runner](../../scripts/validation/feature-trial/SalesOrderJourney.java) loads the approved application candidate and the pinned H2 driver. It has no HTTP listener or scheduler. The application prepares and confirms a single KRW 1,000 monthly order using its regular Spring services. Its own transaction activates the purchaser's grant and inserts the success notice. The runner verifies the owner, committed payment, grant, provider order lookup and event fingerprint. The ordinary dispatcher uses the authenticated loopback SMTP transport. The operator relay only accepts this purchaser's approved success message. Optional customer email and name are omitted from the separate Toss charge request. Cleanup uses the application's refund request, approval, execution and agreement cancellation services. It checks the stored full-refund response, provider CANCELED lookup and local billing-key cleanup status.

Recovery retains the encrypted H2 file and reserves each financial action before submission. An exact same-order provider DONE with a locally stored method can be finalized using the existing reconciliation transaction without another charge. An unresolved issuance, unproved refund or unproved key deletion remains on hold. A previously accepted or uncertain mail submission cannot be sent again. The operator procedure, review digest, relay evidence, and external result belong to WI009/010.

The first extra two-JVM test stopped on Hibernate schema validation after a successful PREPARED close. For the MySQL `@Lob TEXT` mapping on `site_settings.setting_value`, H2 initially created a VARCHAR and Hibernate expected CLOB on reopening. The runner aligns that one column on a new isolated database and validates the persisted schema thereafter. On the corrected candidate, an extra dry test reopened the same order/customer in a fresh JVM, confirmed it, refused a duplicate confirmation, reopened GRANTED, cleaned up without sending mail, and reopened CLEANED. Order and fingerprint agreed across all observed phases. There was one synthetic issue, charge, refund and delete record, no dispatch claim and an encrypted H2 file. A wrong recipient stopped before database creation. The additional test performed zero external requests. The complete ordinary dry journey can be repeated with `python -I -B scripts/validation/feature-trial/sales_order_trial.py dry`.
