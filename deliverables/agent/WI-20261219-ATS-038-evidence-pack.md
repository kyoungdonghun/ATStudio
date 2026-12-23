# Evidence Pack WI-20261219-ATS-038

## Summary and DoD

Implemented a candidate-only annual review using the original KST application timestamp and the paid order's monthly price. Admin creation rechecks the calculation inside the payment lock. Approval does not move the receipt date. An unresolved cancellation can only be queried. A successful payment reversal still needs the separate WI039 entitlement decision.

## References

WI-20261219-ATS-038-handoff.md, REQ-20261219-ATS-014, WI028 and WI030, WI034–036 evidence contracts. Tier 0 injection covered core principles, documentation, development and glossary. Tier 1 pointers were security policy and docs/index.md. Tier 2 covered the above work items, design, UI and local source. Assignee se, local main 2076274 plus working changes, 2026-12-19 KST.

## Evidence pointers

- Candidate sources under src/salesCandidate/java/com/atstudio/atstudio include controller/SalesRefundController and service/SalesRefundPolicy. The existing sales preview interceptor still blocks the admin payment routes. The local additive fixture src/salesCandidate/resources/sales-refund.sql must accompany sales-order-evidence.sql and sales-license-evidence.sql. No schema was applied outside H2.
- Shared Java suffixes under src/main/java/com/atstudio/atstudio include dto/payment/AdminPaymentRefundCreateRequest, service/{RefundPolicy,PaymentHold,AdminPaymentRefundService,PaymentRefundTransactionService}, service/payment/provider/refund/PaymentRefundProviderCommand and service/payment/provider/recurring/{TossBillingProvider,RefundVerification}. The marker-conditioned implementation supplies the review and verification command only to the candidate.
- Review requires an administrator's case and evidence references. Used extras are the reviewed total for separately purchased, used items. A reviewer must check item-level proof and subsequent use. The calculation conservatively subtracts all successful returns on the original payment and floors at zero. Mixed upgrades require manual resolution. Exceptional and monthly decisions require a note. Positive whole KRW only.
- The original request and approval allow continued access. Delivery after receipt, including repeat authorization, prevents ordinary annual execution. Processing, uncertainty and success awaiting correction hold the affected period except duplicate payment returns. A new case cannot supersede an unresolved attempt.
- Recovery requires the same payment, order, total, expected balance, latest transaction, exact reason with refund ID, unique completed cancel rows, amount and overall status. Missing evidence remains pending. The adapter uses order GET on recovery, including stale claims. Manual reconciliation is needed if a result cannot be established or a crash occurred before submission.

## Commands and tests

`gradlew.bat --offline -PsalesCandidate=true test --tests "*SalesRefund*" --tests "*AdminPaymentRefundServiceTest" --tests "*PaymentRefundResilienceIntegrationTest" --console=plain`

The final 22:45:34 KST run passed 47 tests, zero skips. XML counts in build/test-results/test were 13 admin, 14 lease, 8 SalesRefundMathTest, 11 SalesRefundVerificationTest and one SalesRefundTest H2/JPA scenario. These reports are transient. The scenario constructs the policy as a test bean, checks the paid snapshot despite changed list pricing, rejects incorrect amounts and missing snapshots, blocks post-application repeats, retains access at intake, holds on unknown outcome, keeps a failed lookup pending, recovers once, and checks duplicate-payment exclusion via a synthetic reason-code change. Mock HttpClient verifies GET-only recovery. A separate shared-output run at 22:44:21 had a discovery error for SalesRefundPolicy. The focused run confirmed the class present and passed after other builds moved off that directory.

## Risks and rollback

No live key, external call, user data, service change or deployment. Synthetic tests do not establish Toss response behavior, concurrent MySQL locking, legal compliance, real usage, UI quality or permission to sell. Review the evidence matching and unresolved-case handling before any operational use. To withdraw the local change, omit the candidate and revert only these WI038 edits in coordination with WI037/039. Preserve all ledger and review evidence.

## Combined verification addendum from the MA

The MA reported the following independent results on 2026-12-19 KST. These observations supplement the focused WI038 results above.

- At 22:45, the MA used the guarded `prepareSalesCandidate` JAR with an isolated local MySQL 8.0.45 temporary schema containing 52 base tables and 9 candidate tables. A synthetic KRW 299,000 annual payment produced a KRW 299,000 first-day preview. Use after receipt blocked the automated preview.
- A fixture set the revocation flag. Repeat download was denied and history remained available. This checked the effect of the flag without exercising the entire correction workflow.
- Two simultaneous checkout claims yielded one `CALL_PROVIDER` decision and one blocked claim. No provider call occurred. This checks checkout contention only. It does not establish MySQL refund concurrency behavior.
- The owner's proof request returned HTTP 200 and the nonowner's returned 404. HTTP download and consent requests both returned 403. The temporary harness was not retained.
- At 22:47, the MA's combined offline Gradle run with `-PsalesCandidate=true` included WI037, WI038 and WI039. All 432 tests passed with zero failures, errors or skips. This combined count overlaps focused coverage.

The MA used no real external services and performed no operational migration or end-to-end provider trial.

