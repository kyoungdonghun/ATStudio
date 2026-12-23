# Evidence Pack · WI-20261220-ATS-062

## Summary

On 2026-12-20 KST, cr reviewed the local opt-in JOURNEY application on Windows main 2076274 with working changes under [REQ-020](../user/REQ-20261220-ATS-020.md). The final sources passed 152 focused Java checks across the two source sets.

## Scope / DoD Check

- [x] Bind the local buyer to their verified account after a failed registration rolls back.
- [x] Reject ambiguous key issuance and charge evidence before granting access.
- [x] Keep the stored key for a declined order when provider deletion is uncertain and protect later attempts from a stale cleanup.
- [x] Preserve the 129-route allowlist and the separate 125-route integrated mode. Run release, restricted, attachment, recording and journey tests.
- [x] Hand the final JAR to the local synthetic HTTP and browser checks. Their end-to-end dispositions belong to WI-064 and WI-065.

## Reference Documents (Tier 0-2)

[Injected packet](WI-20261220-ATS-062-handoff.md) under .claude/config/context-injection-rules.json. Role cr, application and test review. Tier 0 core principles, development, documentation, glossary and frontend standards. Tier 1 quality gates, security, access control and versioning. Tier 2 index, evaluation template and React guidance. Prior evidence WI-058 through WI-061.

## Evidence Pointers

- [EmailService](../../src/main/java/com/atstudio/atstudio/service/EmailService.java) previously swallowed verification delivery failure. Sales archives now return 503 on failed submission so the registration transaction rolls back. Reuse of a previously verified sales account is rejected inside the locked verification path. The ordinary reset and notification behavior remains unchanged.
- [RestrictedSales](../../src/salesRelease/java/com/atstudio/atstudio/config/RestrictedSales.java) and [SalesJourney](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesJourney.java) accommodate a consumed auto-increment ID after rollback. The two seeded accounts and one exact synthetic buyer are still required for purchase. Payment and download check the authenticated principal against the verified buyer in the fixture database, plus the existing WAV digest and catalog checks. Verification requires a single UUIDv4 parameter.
- [IntegratedRoutes](../../src/salesRelease/java/com/atstudio/atstudio/config/IntegratedRoutes.java) previously allowed omitted mode headers. JOURNEY requires exactly one matching header on all requests except GET capabilities bootstrap. [Gradle](../../build.gradle) verifies the exclusive route manifest in the assembled JAR.
- [TossBillingProvider](../../src/main/java/com/atstudio/atstudio/service/payment/provider/recurring/TossBillingProvider.java) previously accepted a successful key response without checking which customer it belonged to. Sales archives require an exact match, valid textual key, card method, success status and unambiguous JSON. [ChargeVerification](../../src/main/java/com/atstudio/atstudio/service/payment/provider/recurring/ChargeVerification.java) checks the card method on charge and lookup and rejects contradictory decline evidence. Existing checks cover order, amount, currency, status, approval time and payment key. If a charge includes a customer key it must match. A definite refusal can now exercise billing-key deletion on the same local fake endpoint.
- The initial implementation considered any 2xx response a completed deletion. The [Toss reference](https://docs.tosspayments.com/reference) specifies an empty body and HTTP 200. The candidate now also preserves the project's existing explicit 400 already-removed result. Ambiguous statuses and payloads require reconciliation.
- [BillingAgreementApplicationService](../../src/main/java/com/atstudio/atstudio/service/BillingAgreementApplicationService.java) now reuses the cleanup executor on a declined initial sales charge. [PaymentCommandTransactionService](../../src/main/java/com/atstudio/atstudio/service/PaymentCommandTransactionService.java) records the failure and claims cleanup in one transaction. A separate transaction verifies the order, agreement, ciphertext and lease before applying the result. An uncertain deletion retains the encrypted key and fingerprint, cancels the agreement, sets cleanup to PENDING_PROVIDER_CONFIRMATION and records an incident. Tests include [late responses and stale leases](../../src/test/java/com/atstudio/atstudio/service/PaymentCommandTransactionFenceTest.java).

## Commands & Outputs

Use ATS_SALES_RELEASE_ID=ats-local-14r-20261220 for the salesRelease commands only.

    .\gradlew.bat --offline -PsalesRelease=true --max-workers=3 bootJar
    .\gradlew.bat --offline -PsalesRelease=true --max-workers=3 test --tests '*SalesJourneyTest' --tests '*IntegratedRoutesTest' --tests '*RestrictedSalesTest' --tests '*SalesReleaseTest' --tests '*IntegratedAttachmentPolicyTest' --tests '*SalesRecordingTest' --tests '*EmailServiceTest' --tests '*TossBillingProviderTest' --tests '*PaymentCommandTransactionFenceTest' --tests '*BillingAgreementApplicationServiceTest' --tests '*BillingAgreementCleanupProviderExecutorTest'
    .\gradlew.bat --offline -PsalesCandidate=true --max-workers=3 test --tests '*SalesChargeVerificationTest'

All three succeeded. The intermediate JAR 223c0b1a was superseded after tightening verification. The next JAR f5d8933f passed the initial 117 checks before the parent review identified ambiguous deletion. Final build/sales-journey-java/libs JAR SHA-256 5d4d5ccb82a26ce30a8b08b483748b996f8ffaf81ec9cd4bd35256f02d1940ec.

## Tests

- build/sales-journey-java/test-results/test reported 110 passed, 0 failures, errors or skips. This includes [6 journey tests](../../src/salesReleaseTest/java/com/atstudio/atstudio/config/SalesJourneyTest.java), 5 integrated routing, 16 restricted, 10 release, 2 attachment, 2 recording, 18 ordinary email, 22 ordinary provider, 19 billing agreement, 4 cleanup executor and 6 transaction tests.
- build/test-results/test reported [42 sales provider tests](../../src/salesCandidateTest/java/com/atstudio/atstudio/service/payment/provider/recurring/SalesChargeVerificationTest.java) passed with 0 failures, errors or skips. The ordinary provider and sales-specific tests exercise different code paths.

## Risks / Rollback

Only loopback and fake evidence were in scope. Test fixtures accept CARD and 카드. Actual provider responses, billing-key deletion, external mail delivery and later reconciliation still need separate validation. A lost SMTP acknowledgement can leave an unusable link in a mailbox, with the failed registration and its token rolled back. Stop the local trial and use HOLD to withdraw the opt-in mode. No external service, live database, backup reservation or Git reference was changed.
