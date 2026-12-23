# Evidence Pack · WI-20261220-ATS-097

## Summary

SE independently reviewed WI-096 on Windows, 2026-12-20 KST. Local main 2076274 plus existing working changes. The synthetic candidate reproduced stale retry advice, retry retention, integration error classification and a historical license date discrepancy. Thirteen new integration cases cover these and local settlement recovery.

## Scope / DoD Check

- [x] Exercise monthly and annual price approval, initial refusal, reply classification, retry eligibility and recoverable settlement failure.
- [x] Verify reuse of one license across the original and renewed order, including the previous paid day and a correction override.
- [x] Run targeted cases and candidate regression tests without deployment or external transactions.

## Reference Documents

[REQ-030](../user/REQ-20261220-ATS-030.md), [handoff and injected references](WI-20261220-ATS-097-handoff.md), [prior work](WI-20261220-ATS-096-evidence-pack.md). The MA supplied Tier 0 core principles, development, documentation, glossary and frontend standards, Tier 1 quality, security, access and versioning rules, and Tier 2 decision entry, evaluation template and frontend references. WI-098 and WI-099 provided review findings.

## Evidence Pointers

- [RenewalNoticeService](../../src/main/java/com/atstudio/atstudio/service/RenewalNoticeService.java) checks the first retry against the frozen terms with [OrderEvidence](../../src/main/java/com/atstudio/atstudio/service/OrderEvidence.java). [SalesOrderEvidence](../../src/salesCandidate/java/com/atstudio/atstudio/service/SalesOrderEvidence.java) shares the comparison. Dispatch reads without taking a terms lock while holding a mail row. Settlement uses a locking read.
- [PaymentCommandTransactionService](../../src/main/java/com/atstudio/atstudio/service/PaymentCommandTransactionService.java) checks a due failed sales order before claiming the next provider attempt. If its terms cannot be confirmed it retains the failed order, suspends retries and queues [a specific stop reason](../../src/main/java/com/atstudio/atstudio/service/BillingNotices.java). The original paid period stays intact.
- [RecurringRenewalService](../../src/main/java/com/atstudio/atstudio/service/RecurringRenewalService.java) uses [BillingChargeResult](../../src/main/java/com/atstudio/atstudio/service/payment/provider/recurring/BillingChargeResult.java) and the existing [ChargeVerification](../../src/main/java/com/atstudio/atstudio/service/payment/provider/recurring/ChargeVerification.java) decline codes for the sales mode. Non-confirmed failures enter PENDING_PROVIDER_CONFIRMATION without scheduling a card retry.
- [SalesLicenseEvidence.history](../../src/salesCandidate/java/com/atstudio/atstudio/service/SalesLicenseEvidence.java) projects the inclusive final day when the successor renewal approval displaced it that day. The exact replacement timestamp remains visible. Revocations and recorded corrections take precedence. The stored grant dates remain disjoint.
- [Integration tests](../../src/salesCandidateTest/java/com/atstudio/atstudio/service/SalesOrderEvidenceIntegrationTest.java) use scheduledIncrease to align synthetic quote, consent, approval, period and grant dates, including the prior purchase used to issue the original license. Tests use two billing cycles, simulated dates and in-memory bytes. [Notice unit tests](../../src/salesCandidateTest/java/com/atstudio/atstudio/service/SalesBillingNoticeTest.java) model a changed and a matching offer.

## Commands and outputs

Windows PowerShell at the project root. The first two filters below represent the original reproductions before the corresponding fixes.

    .\gradlew.bat --offline -PsalesCandidate=true --max-workers=3 test --tests '*SalesOrderEvidenceIntegrationTest.queuedRetry*' --console=plain
    .\gradlew.bat --offline -PsalesCandidate=true --max-workers=3 test --tests '*SalesOrderEvidenceIntegrationTest.renewalDay*' --tests '*SalesOrderEvidenceIntegrationTest.ambiguousRenewal*' --console=plain
    .\gradlew.bat --offline -PsalesCandidate=true --max-workers=3 test --tests '*SalesOrderEvidenceIntegrationTest.queuedRetry*' --tests '*SalesOrderEvidenceIntegrationTest.ambiguousRenewal*' --tests '*SalesOrderEvidenceIntegrationTest.renewalDay*' --tests '*SalesOrderEvidenceIntegrationTest.postNoticeFailureDuring*' --tests '*SalesOrderEvidenceIntegrationTest.*Increase*' --tests '*SalesBillingNoticeTest' --console=plain
    .\gradlew.bat --offline -PsalesCandidate=true --max-workers=3 test --tests '*SalesCandidateTest' --tests '*SalesBillingNoticeTest' --tests '*SalesLicenseEvidenceTest' --tests '*SalesOrderEvidenceIntegrationTest' --tests '*SalesRefundMathTest' --tests '*SalesRefundTest' --tests '*SalesChargeVerificationTest' --tests '*SalesRefundVerificationTest' --tests '*RecurringRenewalCommandIntegrationTest' --tests '*RecurringRenewalServiceTest' --tests '*TossBillingProviderTest' --tests '*PaymentCommandTransactionFenceTest' --tests '*BillingMailOutboxIntegrationTest' --tests '*BillingAgreementApplicationServiceTest' --tests '*DownloadServiceTest' --tests '*LicenseServiceTest' --console=plain
    git diff --check -- src/main src/salesCandidate src/salesCandidateTest

## Tests

- A missing static assertion qualifier initially prevented compilation. With SoftAssertions qualified, the first five retry cases failed. Four allowed a now-inaccurate retry notice. All five retained the due retry after terms changed, including a disabled product. No extra charge was observed.
- The second reproduction failed six cases. Four synthetic failures were recorded as FAILED instead of pending confirmation. Monthly and annual license histories reported December 19 for a December 20 delivery before renewal.
- After correction the focused suite passed 32/32. The two recovery cases throw after settlement and outbox insertion, retain PROVIDER_SUCCEEDED with no new local payment, grant or success notice, then scan the following logical day. Repeated finalization and a further scan leave the single renewed payment, current entitlement and notice, with exactly two charge calls including the initial subscription.
- Regression suite passed 349/349 in 16 JUnit XML files under build/test-results/test, with zero failures, errors or skips. This includes the focused run, all eight candidate classes and the expanded 87-case SalesOrderEvidenceIntegrationTest. Git whitespace check exited 0 for tracked paths.

## Risks / Rollback

The simulated clock and H2 MySQL mode do not establish real timer execution, provider replies, historical migration, production mail delivery or HTTP downloads. No live effects, deployment, backup jobs or Git writes. Pending outcomes need reconciliation before another charge. A rollback should reverse the above implementation and test edits as a matched set, preserving the earlier working tree. Keep deployment on hold pending release integration and acceptance.
