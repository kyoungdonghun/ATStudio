# WI-20261203-ATS-001 · Recurring price consent

## Decision and scope

REQ-20261203-ATS-001 authorizes the local sales candidate. The controlling copy is the price-increase/free-to-paid row of WI-20261201-ATS-011. Terms publication and the renewal reminder do not establish price consent. References from the handoff are the core principles, development standards, documentation standards, glossary and security policy. WI003 owns the mail transport and WI002 owns the combined native schema check.

## Evidence pointers

- `entity/Subscription.java`, `SubscriptionPriceChange.java` and `SubscriptionPriceDecision.java` under the existing Java application package define immutable plan, cycle, amount, effective-date and per-owner choice records. Korean calendar days govern effective prices. The catalog, checkout, upgrade and renewal paths read the applicable rate. A renewal retry retains its original billing-period quote.
- `controller/SubscriptionPricingController.java` limits scheduling to sales-mode admins and choices to signed-in members. `service/PricingConsentService.java` records recipient, version, decision and time. A newly initiated purchase at the full published rate references its completed order. A member choosing a different product/cadence can acknowledge its existing version/amount. An old quote or a member attempting to submit the internal checkout marker is rejected.
- `service/PaymentCommandTransactionService.java` serializes the renewal with the agreement and checks consent both before claiming an order/retry and before submitting the provider request. Missing, declined or withdrawn consent suspends the renewal and preserves the paid-through date. A withdrawal ordered after final submission authorization applies to subsequent requests. Provider outcomes already recorded as successful retain their reconciliation and finalization path.
- `service/RenewalNoticeService.java` uses the actual due-date price for D-3 and suppresses an unauthorized changed-price reminder. `service/BillingNotices.java` distinguishes automatic renewal, entitlement through the current end date, download/re-download after expiration and separate refund handling.
- `frontend/src/pages/admin/PlanPriceAnnouncement.tsx` displays product, amount and date for operator confirmation. `frontend/src/pages/subscriber/PricingConsentPanel.tsx` displays the old and new rate, cadence, payment method, date and consequences with explicit accept, decline and withdrawal actions.
- `scripts/database/manual-wi20261203-001-subscription-pricing.sql` is the additive existing-install migration for the two new tables. `src/main/resources/schema.sql` includes the fresh-install equivalents. The common billing-mail enum migration and dispatch guards are owned by WI003.

## Reproduction

```powershell
.\gradlew.bat test --offline --tests '*RecurringRenewalCommandIntegrationTest' --tests '*SalesCandidateJourneyIntegrationTest' --tests '*PaymentCommandTransactionFenceTest' --tests '*UserSubscriptionServiceTest' --tests '*SubscriptionUpgradeCommandIntegrationTest' --tests '*BillingMailOutboxIntegrationTest' --tests '*BillingAgreementPrepareToConfirmIntegrationTest' --console=plain
cd frontend
npm test -- src/test/pricingConsent.test.tsx
npm run typecheck
```

The tests use isolated H2 data, the actual application services, a fake payment provider and mocked mail transport. The MockMvc journey passes through the normal sale, admin and member endpoints. The UI tests drive the two React forms with mocked HTTP clients. The separate WI002 native check exercises the migration. Historical official TEST orders and real inboxes are covered by their own evidence.

On December 3 KST the focused Gradle command passed 71 test cases (0 failures, 0 skipped). This includes 14 renewal integration cases, 3 renewal fence cases, 1 complete MockMvc sales journey, 8 outbox cases, 3 prepare-to-confirm cases, 21 upgrade cases and 21 member-service cases. The two pricing React cases passed. TypeScript and scoped ESLint reported no errors.

## Acceptance

- An increase is scheduled within 30 days and is immutable. Only one future version per plan/cycle is accepted. Price reduction or retraction of a published offer is outside the implemented admin action.
- D-31, D-30, D-1 and effective-day accept boundaries, a zero-price starting point, one consenting member versus another declining or remaining silent, unrelated owner isolation and amount-specific reminder eligibility have focused coverage.
- An authorized increase charges the approved amount. A withdrawal between claim and provider submission cancels the unsubmitted order. A withdrawn approval before a known-failed retry prevents the retry. A historic grant for another revision does not authorize the next increase.
- The operator’s price announcement is independent of general terms campaigns and of marketing. Renewals without managed price changes preserve existing behavior. Administrative database edits to catalog prices are outside the normal application entry point.

## Operation and recovery

Independent cross-review of WI002 on December 3 KST checked member consent, administrator publishing, dispatch-time eligibility and UI roles. An early audience snapshot and legacy marketing consent without a bound policy were corrected by WI002. The reviewer ran `MailCampaignIntegrationTest` independently (8/8) and `MailCampaignWorkflow.test.tsx` (3/3). The public notice retains its edit/delete guard through the effective date.

This work uses isolated local fixtures. No real account, SMTP delivery, provider call or server migration was performed by this WI. Do not roll a sales application back to an older binary that ignores consent while renewal processing is enabled. Pause recurring processing first and retain the price and decision audit records.
