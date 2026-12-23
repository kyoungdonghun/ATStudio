# Evidence Pack: WI-20261219-ATS-034

## Summary

Independent review of first purchases found duplicate submission across orders, stale eligibility and acceptance of invalid consent. The local candidate now rejects these cases and preserves provider success across local recovery.

## Scope / DoD Check

- [x] Reviewed WI031 with the WI032 and WI033 boundaries on local `main` at `207627434fa350a8908f9d4eb02d1115a9ce9496` plus the existing worktree. Review date was 2026-12-19 KST.
- [x] Reproduced five incorrect outcomes and one JSON coercion before correcting them. Added positive and negative tests, including card replacement, a future price increase, cleanup, successful replay and a failed local finalization.
- [x] Kept the candidate web payment hold and separate original-file hold. No live accounts, provider traffic, mail, operational changes, backup actions or Git writes. No schema change in this WI.

## Reference Documents

The [handoff](WI-20261219-ATS-034-handoff.md) assigns cr to [REQ-013](../user/REQ-20261219-ATS-013.md). The coordinator supplied the Tier 0 context under `.claude/config/context-injection-rules.json`.

| Tier | Pointers | Use |
| --- | --- | --- |
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` | Scope, Java 17, service boundaries, evidence |
| 1 | `docs/index.md`, `docs/policies/security-policy.md` | Decision entry, private data boundaries |
| 2 | [WI030](../user/WI-20261219-ATS-030-summary.md), [acceptance cases](WI-20261219-ATS-030-evidence-pack.md) and linked WI027–029 | Business approval, monthly list price, consent and period criteria |
| 2 | [WI031](WI-20261219-ATS-031-evidence-pack.md), [WI032](WI-20261219-ATS-032-evidence-pack.md), [WI033](WI-20261219-ATS-033-evidence-pack.md), `docs/design/`, `docs/ui/`, `src/`, `frontend/` | Prior implementation, UI and proof contracts coordinated with WI035 and WI036 |

## Evidence Pointers

Java paths below are relative to `com/atstudio/atstudio/` in each source set.

- `src/main/java` — `dto/payment/{PurchaseQuote,BillingAgreementConfirmRequest}.java` and `service/OrderEvidence.java` expose the quoted plan, member type and all three quotas, and carry an optional callback quote ID. Only the candidate subscription purchase requires that ID. Card replacement and ordinary TEST reject an unexpected quote ID.
- `src/main/java` — `service/BillingAgreementApplicationService.java` lines 127–182, 211–216, 287, 341 and 476–498 use Seoul time for candidate checkout and avoid clearing a later stored key after a failed candidate storage transaction. `service/PaymentCommandTransactionService.java` lines 182–243 and 407–430 recheck ownership, agreement, subscription source, company approval and quote under local locks. Provider calls remain outside these transactions.
- `src/salesCandidate/java` — `service/SalesOrderEvidence.java` lines 39–121 and 139–183 verify the callback against the stored order and accepted quote, reject future consent and deleted buyers, and match the paid period to the quoted end date. A locking current read under the agreement lock checks other processing, unknown-outcome and provider-success orders. Pending or failed key cleanup cannot authorize a second submission with the stored key still present.
- `src/salesCandidate/java` — `controller/PurchaseConsentController.java` lines 25–36 require explicit JSON boolean true for each choice. The HTTP request shape is unchanged.
- `src/salesCandidateTest/java` — `service/SalesOrderEvidenceIntegrationTest.java` lines 115–365 cover the service path with real transactions and candidate DDL on isolated in-memory H2 in MySQL mode. The fixture uses a synthetic recurring provider with transaction assertions, mocked key protection, an explicit candidate bean and synthetic identities. The JSON test binds directly with Jackson and calls the controller.

## Commands & Outputs

From the repository root using the cached JDK 17 build and offline dependencies, run the first filter alone for the focused suite or the entire command for regression.

```powershell
.\gradlew.bat --offline -PsalesCandidate=true test --tests '*SalesOrderEvidenceIntegrationTest' --tests '*BillingAgreementApplicationServiceTest' --tests '*BillingAgreementPrepareToConfirmIntegrationTest' --tests '*BillingAgreementChargeTimestampIntegrationTest' --tests '*PaymentControllerTest' --tests '*SalesCandidateTest' --tests '*BillingAgreementFailurePersistenceIntegrationTest' --tests '*BillingAgreementPrepareIdempotencyIntegrationTest' --console=plain
```

The transient Gradle XML under `build/test-results/test/` was read before returning the shared build directory. The controller wildcard selected both payment controllers. `git diff --check` on the three tracked Java changes reported only Windows line-ending notices.

## Tests

| Run on December 19 KST | Result and action |
| --- | --- |
| 22:22 before changes | 12 tests, 5 failed. A lost initial-charge result allowed a different accepted order on the same agreement to submit a second confirm and charge. Another order could finish during first authentication. Withdrawal, loss of business approval during authentication and a future consent time each failed to stop submission. The scheduled price change already stopped the old quote and refreshed its version and next amount. |
| 22:25 intermediate regression | 117 tests, 7 failed at the read immediately after writing consent. The time comparison exposed rounding to DATETIME(6). Truncated both recorded timestamps and comparisons to microseconds. |
| 22:27 focused | 17 tests, 1 failed. Jackson converted numeric 1 to an affirmative choice. The request creator now checks uncoerced JSON values. |
| 22:28 focused | All 18 passed, including explicit booleans, missing or swapped quote IDs, refusal during cleanup, card-only replay without a charge, and successful recovery after a simulated paid-period mismatch with only one provider charge. |
| 22:29 regression | 146 passed in 9 suites, 0 failures, errors or skips. Candidate orders 18, candidate guards 33, admin and user payment controllers 19 and 24, application 19, timestamps 6, failure persistence 4, prepare idempotency 20 and prepare-to-confirm 3. |

The coordinator separately reported an interim candidate JAR check around 22:25 KST on an isolated MySQL 8.0.45 Spring fixture. Two simultaneous acceptances produced one row. Two distinct accepted annual orders for one synthetic individual competed at a two-thread barrier. One claim returned CALL_PROVIDER, one returned BusinessException, one order entered PROCESSING and no provider was called. This observation predates the final precision and request parsing fixes.

## Risks / Rollback

The synthetic tests do not establish provider behavior, final policy wording, live payment readiness or a released B2 deployment. The server validates the authenticated order, saved quote, stored consent and current eligibility before submission. Verification of a specific provider authorization against a checkout session still requires an approved provider trial. A conflict after provider success preserves the provider result and blocks a new submission. Reconcile delayed approvals and period discrepancies before any corrective action. Renewal, refund and actual rights registration remain separate.

Keep checkout closed during rollback. In a disposable working copy restore only WI034 hunks with the matching WI036 client contract, preserving WI031 and unrelated pending changes. Discard only isolated test fixtures. Preserve any durable orders, consents, provider outcomes and periods.
