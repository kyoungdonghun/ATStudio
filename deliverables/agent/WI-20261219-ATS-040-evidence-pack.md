# Evidence Pack for WI-20261219-ATS-040

## Summary

Independent review of WI037 on local Windows main `207627434fa350a8908f9d4eb02d1115a9ce9496` plus the shared working tree. Reviewer cr, 2026-12-19 KST. The final focused offline run passed 82 tests.

## Scope and DoD

- [x] Correct identified charge ambiguity, retry consent, cancellation, claim serialization, expired agreement and reconciliation defects.
- [x] Preserve a full final paid date, successive month-end adjustment and the first attempt plus at most two retries through D+3. A retry does not move the prior paid end date.
- [x] Preserve ordered payment terms and distinguish confirmed internal zero-price selections from damaged records.
- [x] Use isolated synthetic fixtures. The handoff has no successor.

## Reference documents

The [handoff](WI-20261219-ATS-040-handoff.md) injects the cr role with tiers 0 and 1 per `.claude/config/context-injection-rules.json`.

| Tier | Inputs | Use |
|---|---|---|
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` | Business constraints, service boundaries and evidence |
| 1 | `docs/policies/{security-policy,quality-gates}.md`, `docs/index.md` | Data and execution boundaries |
| 2 | [REQ015](../user/REQ-20261219-ATS-015.md), WI030, WI037–039 evidence, `docs/design/payment-refund-receipt-settlement-policy.md`, `src/{main,salesCandidate,salesCandidateTest,test}` | Scope, evidence contracts, actual checkout and settlement paths. The latest user decision on D+3 supersedes earlier grace language. |

## Evidence pointers

Java names below are relative to `com/atstudio/atstudio`. All production changes in this WI are local source changes. The ordinary build has no candidate marker or order-evidence implementation.

| Observation | Correction and regression |
|---|---|
| A second unsubmitted checkout blocked an otherwise valid cancellation. The billing-key cleanup path did not check in-flight charges. Replacing a card could reactivate a cancelled agreement. | `service/{OrderEvidence,BillingAgreementPrepareTransactionService,BillingAgreementApplicationService,BillingAgreementCleanupTransactionService,UserSubscriptionService,PaymentCommandTransactionService}` and candidate `service/SalesOrderEvidence.hasSubmittedOrder`. Check current submitted or unresolved orders under the agreement lock. Guard key cleanup, re-registration and replacement. See `unsubmittedSiblingCheckoutCannotBlockCancellation`, `cardReplacementCannotReactivateCancelledRenewal` and `simultaneousRenewalWorkersCannotBothClaim`. |
| Missing the first scan left an expired subscription tied to an ACTIVE agreement that prevented a fresh purchase. Stale pending-order expiration could overwrite a new claim. | `service/SubscriptionScheduler`, `repository/PaymentOrderRepository.findSalesExpirableForUpdate`. Lock eligible rows before expiration, suspend a lapsed agreement without a legitimate retry, retain unresolved claims. See `missedFirstRunClosesAgreementAndAllowsFreshCheckout` and `unknownPaymentSurvivesExpiryWithoutNewAttempt`. |
| Retry consent disappeared after expiry. Prior upgrade declines counted toward a separate renewal. | `service/PricingConsentService.choices` limits post-term decisions to withdrawal of the original due-date revision. `PaymentCommandTransactionService` checks price, cancellation and dates immediately before submission and counts attempts on this order. See `withdrawalDuringRetryUsesOriginalDueDateAndPreventsSubmission` before and after claim, `delayedSubmissionAfterRetryDeadlineCannotRemainProcessing` and `retriesDoNotExtendAccessAndThirdDeclineStops`. |
| A catalog edit between claim and finalization could alter monthly list price or permitted use. Planning and upgrade claim previously committed separately. | `src/salesCandidate/resources/sales-order-evidence.sql` adds `sales_order_terms`. `SalesOrderEvidence.captureTerms` preserves the initial terms for each renewal and upgrade, including zero price. Retries compare terms. Finalization consumes the stored identity, price, limits and scope. `claimPlannedUpgrade` joins the selection transaction. See `renewalUsesClaimedTermsAfterLaterCatalogEdits`, `paidUpgradeKeepsPeriodAndChangesCycleOnlyAtRenewal` and `outdatedPlanSelectionCannotChargeOrChangeTier`. WI042 consumes the same terms. |
| Missing order identity in a recovery response could fall back to the requested order. Charge parsing accepted non-DONE status and truncated fractional values. Ambiguous client errors could result in retries. | `service/payment/provider/recurring/{TossBillingProvider,ChargeVerification}`. Strict candidate JSON and matching identity, nonempty transaction, exact integral KRW, DONE and offset-bearing nonfuture approval on direct charge and lookup. The local decline allowlist is limited to REJECT_CARD_PAYMENT, INVALID_CARD_NUMBER and NOT_ENOUGH_BALANCE on 400/403 without conflicting success evidence. Other uncertain results require reconciliation. See `SalesChargeVerificationTest`. |
| Reconciliation treated zero-price upgrades as missing payments, flagged ordinary retry windows and rejected a new purchase bound to an expired subscription. | `service/PaymentReconciliationTransactionService`, `PaymentCommandTransactionService.matchesLapsedPurchase` and `SalesOrderEvidence.isLocalUpgrade`. Exempt only a matching no-attempt upgrade with terms, period and grant, without a payment row. Retain anomalies outside a bounded failed renewal. Revalidate prior subscription identity for lapsed purchases. See `zeroUpgradeOnlyAfterSelectionAndWithoutCharge`, `retryReconciliationRequiresActualFailedOrderAndDateWindow` and `lapsedPurchaseWithUnknownOutcomeRequiresExactLookupBeforePostingOnce`. |

## Commands and outputs

The independent Gradle project cache, build output and transient logs were under `%TEMP%/wi040-8173cb31`. Reproduce in an unused temporary directory from the repository root.

```powershell
$p = Join-Path $env:TEMP ("wi040-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory $p | Out-Null
$init = Join-Path $p 'isolated.gradle'
$out = (Join-Path $p 'out').Replace('\','/')
Set-Content -Encoding utf8 $init "allprojects { layout.buildDirectory.set(new File('$out')) }"
Add-Content -Encoding utf8 $init "allprojects { afterEvaluate { sourceSets.test.java.include '**/BillingAgreementCommandIntegrationTestSupport.java', '**/SalesOrderEvidenceIntegrationTest.java', '**/SalesChargeVerificationTest.java', '**/TossBillingProviderTest.java' } }"
.\gradlew.bat --offline --no-configuration-cache --project-cache-dir "$p/cache" -I $init -PsalesCandidate=true --max-workers=2 test --tests "*SalesOrderEvidenceIntegrationTest" --tests "*SalesChargeVerificationTest" --tests "*TossBillingProviderTest" --console=plain
```

## Tests

- Early `red.log` and `red2.log` compile failures captured an in-progress WI041 refund constructor and interface change. An attempted exclusion in `red3.log` also failed because the grant fixture needs the refund class. Restored all main sources and restricted test compilation to the four sources above.
- `red4.xml` reproduced the ACTIVE agreement, blocked cancellation and missing withdrawal. The fourth test failed while terms capture was only partially wired. The original late catalog read was identified by inspection.
- `trial1.log` failed 9 of 32 on the H2 check constraint using IN across closed connections. Replaced it with distinct amount constraints for positive renewals and nonnegative upgrades. `trial2.log` passed the four focused cases. `trial3.log` passed 79 tests.
- `trial4.log` and `out/test-results/test/TEST-*.xml` at 23:03 KST recorded 38 `SalesOrderEvidenceIntegrationTest` cases, 22 `SalesChargeVerificationTest` cases and 22 existing `TossBillingProviderTest` cases. All 82 passed, zero failures, errors or skips. Results overlap earlier focused runs. The concurrent H2 test observed exactly one provider claim for two competing workers. Tracked source whitespace check passed with Windows line-ending notices.

## Risks and rollback

- The tests use an in-memory H2 MySQL-mode fixture, a fake recurring provider, mock HTTP and the existing local HTTP test fixture. They do not verify native MySQL lock timing, a production scheduler, provider error semantics, live billing, operational migration, user mail or UI. The provider tests explicitly select the candidate branch. No external request, operational data, backup or Git write.
- Missing or inconsistent evidence stays blocked. The decline allowlist is a conservative local choice pending provider acceptance. The new terms table has no backfill. Historical inconsistencies and changes to a bound source subscription can still require manual reconciliation. The real user-cancellation cleanup executor and real provider key deletion were not exercised by this WI.
- Keep the guarded preview and payment holds. To withdraw the local work, omit the candidate switch and review only the WI040 hunks in the listed sources and candidate tests with WI041 and WI042. Preserve original and historical payment evidence, unrelated files and B2 behavior.

## MA cross-WI verification addendum

The MA reported these independent results for WI040–042 on 2026-12-19 KST. The preceding limitations apply to the reviewer's focused run. The two additional MySQL scenarios below cover only the stated synthetic paths.

### Packaging and regression tests

- At 23:02:43, `prepareSalesCandidate` produced the guarded local JAR with payment disabled. SHA-256 was `2713E7F8BDF7F41947BE679E57FC4DCD1301154E119DC9BCCF7CEF6428A5484E`.
- At 23:05, the joint offline `-PsalesCandidate=true` run passed 751 tests with zero failures, errors or skips. Coverage included `Sales*`, payments, renewal, refunds, corrections, reconciliation, entitlement, library, whitelist, billing mail outbox and B2 regressions.
- A separate `-Pb2Test=true` build produced the B2 `bootJar`. The MA verified the B2 marker and absence of the sales marker, sales services and candidate SQL. All 253 local tests passed with zero failures, errors or skips. Output was isolated in temporary directories. The suites overlap each other and the focused checks above, so the counts must not be added.

### Temporary MySQL checks

The MA exercised the guarded candidate JAR with two local JShell fixtures against an ephemeral MySQL 8.0.45 schema with 52 base and 10 candidate tables. All data and provider outcomes were synthetic.

1. At 23:04:38, a KRW 1,000 partial refund retained access. Concurrent annual refund submissions for the remaining KRW 298,000 produced one new request. All three access checks were held during processing. An unknown outcome allowed lookup only. Simulated success brought aggregate refunds to KRW 299,000. Running correction twice produced one revocation, preserved proof and left original file delivery blocked over HTTP. The first assertion incorrectly counted the prior partial refund as a new request. The corrected assertions checked both rows, their statuses and the total.
2. At 23:05:36, the D+3 renewal gap denied use. The fixture changed the price and limit after the renewal claim. Finalization ran twice after simulated approval and produced one renewal ledger entry. The original KRW 29,900 monthly list price and unlimited allowance remained in effect.

The temporary fixtures were not retained. No real provider calls occurred. The MA marked review under [REQ-20261219-ATS-015](../user/REQ-20261219-ATS-015.md) **locally complete**. Deployment, real transactions, external delivery and operational changes remain outside this verification.
