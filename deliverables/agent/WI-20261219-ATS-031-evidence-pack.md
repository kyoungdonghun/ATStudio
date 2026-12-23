# Evidence Pack: WI-20261219-ATS-031

## Summary
2026-12-19 KST, main 2076274 plus existing worktree. Local first-subscription offer, assent and grant evidence for REQ-20261219-ATS-012. No external provider, deployment, mail, backup, credential or operational database action.

## Scope / DoD Check
- Candidate marker only: quote by locked order, exact text and price/limits snapshot, five required flags plus explicit renewal acceptance with server time, immutable one-row receipt per quote.
- Validate before provider contact and after key issuance before charging. Registration without purchase skips purchase evidence. Initial subscription finalization writes a period in the grant transaction. A completed replay returns the prior result. Legacy historical orders are not backfilled.
- B2 source sets omit the candidate controller, storage and DDL. Existing shared prepare DTO constructor retained. Candidate remains blocked for payment HTTP traffic. No permission expansion.

## Reference Documents (Tier 0-2)
[Handoff and injected references](WI-20261219-ATS-031-handoff.md), [REQ](../user/REQ-20261219-ATS-012.md), [design](../user/WI-20261219-ATS-030-summary.md), terms P297-301, WI027-029. Tier 0 scope, DTO/service boundaries and traceability as injected by coordinator.

## Evidence Pointers
- src/main/java/com/atstudio/atstudio/dto/payment/{BillingAgreementPrepareResponse,PurchaseQuote}.java
- src/main/java/com/atstudio/atstudio/service/{OrderEvidence,BillingAgreementApplicationService,PaymentCommandTransactionService}.java — prepareBillingAgreement, claimBillingConfirm, storeIssuedBillingKey and finalizeInitialCharge.
- src/salesCandidate/java/com/atstudio/atstudio/{controller/PurchaseConsentController,service/SalesOrderEvidence}.java
- src/salesCandidate/resources/sales-order-evidence.sql — additive, explicit utf8mb4_unicode_ci matching payment_orders.
- src/salesCandidateTest/java/com/atstudio/atstudio/service/SalesOrderEvidenceIntegrationTest.java — real application and transaction services, local H2 and synthetic provider. approvedOnce also consumes WI033 license proof, with synthetic track and license identities.

## Commands & Outputs
Run from repository root with JDK 17 and cached Gradle dependencies.

```powershell
.\gradlew.bat --offline -PsalesCandidate=true test --tests "*SalesOrderEvidenceIntegrationTest" --console=plain
```

## Tests
- First run also selected *BillingAgreementChargeTimestampIntegrationTest, *PaymentControllerTest and *BillingAgreementApplicationServiceTest. 68 existing tests passed. Four new cases failed in DDL setup because default H2 lacked DATETIME. Changed only the isolated fixture to MySQL mode and applied both real candidate SQL files.
- Second run had two passes and two domain rejections masked by UnexpectedRollbackException. The mandatory read-only verification now joins the outer claim rejection policy for BusinessException. Binding and consent writes still roll back on failure.
- Final six cases passed at 22:16 KST. Replay of prepare, acceptance and callback produced one charge, one joined period and the same order in proof. Wrong owner, wrong quote, missing each individual assent, no renewal consent, absent receipt, expired order, case-only terms changes, changed monthly price under annual billing and changed quota during authentication were rejected.
- Coordinator separately reported MySQL 8.0.45 error 1267 joining under default 0900 collation. After explicit unicode_ci DDL, the temporary 52+5 schema accepted the owner join, rejected mask 30, false renewal and duplicates, and yielded monthly 99900 and the three-month 699300 arithmetic. Separate SQL checks, not processor tests.

## Risks / Rollback
Use only disposable candidate schemas with both additive SQL files, KST local clock and synthetic provider. No migration of production data. Revert only this work item's hunks and discard its isolated fixtures. Do not purge live receipts. No activation of real transactions. Renewals, upgrades, refund reconciliation, policy publication, deferred approvals crossing midnight, retention and live-provider behavior remain separate. Candidate labels are not final published rights. Independent review follows separately.
