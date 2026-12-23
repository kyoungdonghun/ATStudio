# Evidence Pack: WI-20261219-ATS-018

## Summary

2026-12-19 KST · qa-integ · main 2076274 plus local dated records · REQ-20261219-ATS-008. Static payment and mail inventory complete. Paid activation remains on hold.

## Scope / DoD Check

- [x] Distinguish reusable provider and mail paths, intentional pilot restrictions, open product decisions and cutover tests.
- [x] Keep historical TEST, current source and future LIVE evidence separate. No runtime changes.

## Reference Documents (Tier 0-2)

Injected through WI-20261219-ATS-018-handoff per `.claude/config/context-injection-rules.json` for qa-integ, cross-layer readiness.

| Tier | References | Purpose |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Evidence and terminology |
| 1 | docs/policies/{security-policy,quality-gates}.md | Handling and acceptance |
| 2 | docs/index.md, docs/ui/atstudio-front-list.md, deliverables/user/REQ-{20261219-ATS-008,20261104-ATS-002,20261212-ATS-001,20261212-ATS-002,20261213-ATS-019}.md, deliverables/agent/WI-20261213-ATS-130-evidence-pack.md | Release boundaries and dated evidence |
| 2 | frontend/src, src/main, scripts/deployment | Implementation |

## Evidence Pointers

Files authored are this pack and `deliverables/user/WI-20261219-ATS-018-summary.md`. Java paths below start at `src/main/java/com/atstudio/atstudio/`, UI at `frontend/src/`. Each item identifies evidence and a launch condition.

1. **Binary and runtime.** `build.gradle:143-187`, `scripts/deployment/check_sales_candidate.py`, `scripts/deployment/toss_sales_preflight.py:22-41` validate selected inputs such as consent binding, key prefixes, origin and callbacks. The Gradle B2 marker selection and preflight payment mode are separate. `config/B2TestRelease.java:12-57` and `scripts/deployment/b2_release_check/runtime.py:16-22,106-107,132-133` constrain B2 to TEST. `config/AcceptanceStartupGuard.java:68,109-119` and `src/main/resources/application.yml:126-172` do not establish a paid runtime. Require a dedicated artifact without the pilot marker or maintenance entry points, the actual loaded live merchant pair, protected billing keys, matching callbacks, production consent binding and a negative start test for mixed modes. Confirm the merchant agreement and approval separately.
2. **Purchase evidence.** `utils/tossPayments.ts:1,56-87` uses SDK v2. `pages/subscriber/SubscriptionPaymentPage.tsx:463,569,821` gates purchase on the client. `dto/payment/BillingAgreementPrepareRequest.java:9-15` and `BillingAgreementConfirmRequest.java:8-12` do not carry five separate confirmations, their revision and timestamp. Signup consent and price decisions have separate purposes. Set the required evidence standard before launch and verify server enforcement, including stale and missing confirmations, if per-order acceptance must be proven.
3. **Prices and renewals.** `src/main/resources/seed.sql:17-22` has three tiers for each of two customer classes. The highest business monthly seed is 99,900 KRW. Reconcile every monthly and annual offer, usage rights, discounts, checkout, receipt and renewal against the approved catalog and actual DB. `service/PricingConsentService.java:40-110,125-147` schedules increases 1–30 days ahead, records decisions and distinguishes new purchases. `service/PaymentCommandTransactionService.java:52,290,376,632,1124` includes a three-day grace and checks consent before renewal submissions. Check no response, refusal, withdrawal between attempts, explicit acceptance and a separate free-to-paid path if offered. Do not infer authorization from a D-3 reminder or an existing trial.
4. **Processor and exceptions.** `service/payment/provider/recurring/TossBillingProvider.java:60-214,333-400` covers issue, charge, revoke, cancel and lookup. `service/SubscriptionScheduler.java:64,69,96`, `service/RenewalNoticeService.java:37` and `service/PaymentReconciliationService.java:81-85,561-625,638-719` cover scheduled work and matching provider evidence. Verify effective job switches and a single worker. Test delayed/duplicate callbacks, provider timeout, exact approved match and conflicting amounts. Hold ambiguous outcomes. `service/PaymentRefundTransactionService.java:43-45,80,185-208,257` can leave provider confirmation pending and escalate after the same-key replay limit. Reconcile cancellations separately. Never issue a new cancellation merely because the previous reply was lost.
5. **Refund and rights.** `service/BillingNotices.java:42-118` describes cancellation, qualified seven-day withdrawal and annual deductions. `service/AdminPaymentRefundService.java:79-106,128-201,257-272` accepts an operator amount subject to balance limits. The reviewed validation does not calculate eligibility or the annual policy. `service/AdminPaymentEntitlementCorrectionService.java:102-147,255,304` and `pages/admin/PaymentOperationsPage.tsx:123-124,1010-1050` expose separate correction operations. `service/DownloadService.java:71,96-99` checks existing licenses. Establish the manual approval and correction procedure or automate it. Test partial/full refunds, renewal stop, entitlement end, download eligibility, historic rights and truthful notices together. Verify completed months at the correct regular monthly rate, no extra days charged, add-ons deducted once and minimum zero.
6. **Mail.** `service/EmailService.java:209-220`, `service/mail/BillingMailDispatcher.java:18-73`, `deploy/single-vps/restricted-mail/relay.py:189-205,251-252`, `scripts/deployment/b2_release_check/policy_046.py:19-37` and WI-20261213-ATS-046-summary document differing transport/queue selection, loopback authenticated billing relay, B2 mail types and caps. Review effective overrides as well as defaults. Reconcile pending TEST rows before normal dispatch. The pilot 500/month, 15/address/day and spacing rules need a sales capacity decision. Test quota recovery, distinct alert budget, delivery deduplication and inbox receipt, with unknown outcomes reconciled before retry.
7. **Audience and timing.** `service/campaign/{CampaignService.java:30-35,83-115,CampaignDispatcher.java:12-22,CampaignAudience.java:17-47,MailCampaign.java:16,74-75}` and `deliverables/user/REQ-20261201-ATS-004.md:6,20,22`. Keep ads disabled unless consent, opt-out, relay and audience tests are approved together. The recorded policy starts internal preparation D-31, adverse terms notice D-30 and material privacy changes before effect. No January/July periodic promise was recorded. Verify the final adopted text. Distinguish this schedule from D-3 renewal and price acceptance.

## Commands & Outputs

Local `rg -n` for billing, pricing, refund, campaign and release identifiers and bounded `Get-Content` on the above paths yielded the cited locations. No secrets, external calls or runtime data collected.

## Tests

No rerun. Earlier operator evidence in REQ-20261201-ATS-004 line 3 records a 2026-12-02 TEST approval, entitlement, one Gmail message, full refund and key removal. REQ-20261203-ATS-001 records synthetic notices. WI-20261213-ATS-121-summary records a B2 reset receipt. These observations do not establish LIVE authorization, recurring charges or final delivery capacity.

## Risks / Rollback

No deployment or database rollback required for this inventory. At cutover, stop charges and sends on mixed credentials, unresolved TEST carryover, duplicate or mismatched provider results, missing entitlements or inconsistent mail. Preserve transaction evidence and reconcile before resuming. Hand off to WI-20261219-ATS-020.
