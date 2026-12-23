# Evidence Pack · WI-20261220-ATS-132

## Summary and scope

2026-12-20 · qa-fe · Windows · main 207627434fa350a8908f9d4eb02d1115a9ce9496 with existing changes. REQ-20261220-ATS-031 ⑮. Added a dormant browser confirmation contract and direct synthetic tests. No entry, activation, routing, existing checkout, B2, HOLD, pricing, dist or Git changes. No external access, real accounts, credentials, payments or mail.

## References and evidence

Tier 0 and policy pointers in WI-132 handoff. WI-123 lines 85–90 identify the external gap. WI-126 covers the separate synthetic storefront. SubscriptionPaymentPage.tsx lines 571–606 and 1194–1201 allow an unquoted TEST response in ordinary mode. salesRelease/storefrontOrder.ts requires the local inert key. Neither path qualifies for the proposed trial on its own.

- frontend/src/salesRelease/restrictedTestConfirmation.ts lines 23–84 uses requests.ts verifyQuote, including current candidate terms, exact KST renewal date, price versions and consent wording. Additionally binds approved owner, authenticated generation, adult individual eligibility, approved active STANDARD plan, MONTHLY KRW 9,900 now and next, exact HTTPS origin and both callback paths, independently pinned TEST public key, CARD and generated identifiers. Formats follow BillingAgreementPrepareTransactionService.generateOrderId, BillingCustomerKeyGenerator.generate and SalesOrderEvidence line 43.
- Lines 85–102 recheck consent acknowledgement, owner, generation, eligibility, order, plan, selections, time and origin. restrictedTestConfirmation.test.ts lines 81, 105 and 154 use a full synthetic response and the actual SDK loader with a stubbed browser factory. No script download or requestBillingAuth.

## Future restricted entry and residual risks

1. Only after separate release approval supply immutable pins from trusted release configuration, never from URL parameters, prepare response or browser location. Use an independently verified adult account after designated Gmail signup verification. Supply server eligibility and authenticated session state. The prepare DTO carries no owner ID. Server enforcement of owner, order, quote and customer binding remains essential.
2. Reuse SubscriptionPaymentPage.tsx lines 679–760 with its pending lock, ownsCheckout and current session checks. Require the guard on the restricted branch before recordPurchaseConsent(guard.consent). Pass its returned quote ID to guard.afterConsent with fresh session state before and after loadTossPaymentsSdk from utils/tossPayments.ts. Use the latter result immediately with rememberPurchase, payment(sdk), the existing withBillingQuery on validated base URLs and requestBillingAuth. Stop on any failure. Keep local SDK aliases out of that build.
3. Require quoted return only, consumePurchase with the same owner, exact order, amount and cycle, and server reconciliation before any retry. Keep independent server and provider TEST controls, one approval maximum and designated payment notice only. The helper cannot enforce global caps, authenticate release pins or verify provider outcomes. Review candidate versions, final callback queries, access controls and SDK provenance before any activation. No external or end-to-end proof. ⑱ remains on HOLD.

## Commands and tests

Windows frontend local binaries. First guard and SDK tests passed 31/31. Typecheck failed TS2322 at line 95 because the nested function declaration lost customer key narrowing. Changed to a closure after validation and extended the comparison to plan and selections.

- prettier --check and eslint --max-warnings 0 on both new TS files passed after formatting.
- vitest run src/salesRelease/restrictedTestConfirmation.test.ts src/utils/tossPayments.test.ts src/pages/subscriber/SubscriptionPaymentPage.test.tsx --maxWorkers=2 passed 206/206.
- npm.cmd run typecheck passed. No build.

## Rollback and follow-up

Remove only the two unused restrictedTestConfirmation TS files to withdraw the contract. WI-133 should retain the above restrictions and distinguish offline evidence from release integration.
