# Evidence Pack WI-20261219-ATS-041

## Summary

On December 19, 2026 KST the independent refund reviewer reproduced three unsafe acceptances and verified corrections on Windows, local main 2076274 plus the working tree. The final isolated Gradle run passed all 72 focused tests.

## Scope and DoD

- [x] Review WI038 annual calculation, reservation, authorization, execution, recovery, cancellation proof and hold interactions with WI037 and WI039.
- [x] Reproduce defects with synthetic inputs, apply local corrections and verify both denials and accepted cases.
- [x] Preserve B2 guardrails, the separate rights decision and the unresolved allocation hold. No successor is listed.

## Reference documents

The [handoff](WI-20261219-ATS-041-handoff.md) under [REQ015](../user/REQ-20261219-ATS-015.md) assigned cr for independent review. Context order follows `.claude/config/context-injection-rules.json`.

| Tier | Inputs and purpose |
|---|---|
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` for bounded work, service transactions and audit records |
| 1 | `docs/policies/{security-policy,quality-gates}.md` and `docs/index.md` for protected fields, verification and environment limits |
| 2 | REQ015, WI030 and WI037–039 evidence, `docs/design/payment-refund-receipt-settlement-policy.md` and the four Java source trees for policy, provider and correction boundaries |

## Evidence pointers

Paths below start at `src/{source set}/java/com/atstudio/atstudio/`. Sales candidate code runs behind the existing marker. The edits do not change database schemas.

| Finding | Correction and location |
|---|---|
| A reason label alone could exempt a real purchase. A successful correction row alone could release access. | `salesCandidate/service/SalesRefundPolicy.java` methods `requireSeparateDuplicate`, `validate`, `onHold`. Verify a separate charge and a matching original period. Hold real period reversals through a successful correction with a matching decision. Block another award on that payment during the hold. WI042 owns corresponding rights fixtures. |
| A receipt could predate approval within the same day. An intervening upgrade or a concurrent repeat could evade the original review. | The same class checks KST approval, original month anniversaries, purchase-time monthly price, owner, order, payment and case balance again. Use `cycle_start` for adjacent terms. Without cycle evidence overlapping upgrade dates still block automatic handling. `main/dto/payment/AdminPaymentRefundCreateRequest.java` truncates incoming timestamps to database microseconds before calculation. |
| Entry and execution allowed missing or outdated actors in direct service calls. The refund claim did not take the subscription lock used by downloads. | `main/service/{RefundPolicy,AdminPaymentRefundService,PaymentRefundTransactionService}.java` verify the administrator in the principal and the locked account at intake, approval and each claim. The result writer still records an already submitted outcome. Claim the subscription before the refund, exclude unresolved upgrade and renewal submissions, and keep the committed processing hold until disposition. A local review failure before submission is distinct from an inconclusive recovery, which stays pending. |
| A changed currency or swapped historical transaction key could pass with a matching total. | `main/service/payment/provider/refund/PaymentRefundProviderCommand.java`, `recurring/{RefundVerification,TossBillingProvider}.java` in the same provider tree. Verify KRW and the complete set of prior transaction keys and amounts from this original payment. Reject duplicate JSON keys, trailing documents, ambiguous cancellation entries and inconsistent balances. Recovery uses only an order lookup. WI040 owns the charge and payment lookup sections of the shared adapter. |

## Commands and tests

On a Windows checkout with installed offline dependencies, use an isolated build and project cache.

```powershell
$wi = 'ATS-WI041-20261219-local-f371'
$init = Join-Path $env:TEMP "$wi.gradle"
Set-Content -LiteralPath $init -Encoding utf8 -Value "allprojects { layout.buildDirectory.set(new File(System.getProperty('java.io.tmpdir'),'$wi-out')) }"
.\gradlew.bat --offline -PsalesCandidate=true --no-configuration-cache --project-cache-dir "$env:TEMP/$wi-cache" -I $init --console=plain test --tests "*SalesRefund*" --tests "*AdminPaymentRefundServiceTest" --tests "*PaymentRefundResilienceIntegrationTest" --tests "*TossBillingProviderTest"
```

- At 22:53:32 the initial `*SalesRefund*` run failed 3 of 22. The original purchase accepted a duplicate reason, USD passed as KRW, and a different prior transaction key passed. At 22:55:40 all 22 passed after correction.
- At 22:59:14 the expanded command above passed 72 with zero failures, errors or skips. Transient JUnit reports were read from `%TEMP%/ATS-WI041-20261219-local-f371-out/test-results/test`. Runs overlap.
- `salesCandidateTest/service/SalesRefundTest.java` covers one multi-step H2 MySQL-mode JPA scenario. With a separate transaction holding the subscription row, execution remained blocked through a 250 ms check. Committing a newer delivery then stopped the provider call. Other steps check ordinary, stale and removed actors, a genuine separate duplicate, adjacent upgrades, failed preflight versus unresolved lookup, the original KST receipt, hold and recovery.
- `salesCandidateTest/service/payment/provider/recurring/SalesRefundVerificationTest.java` ran 14 tests including mocked HTTP GET recovery and reordered cancellation history. Unchanged suites contributed 8 math, 13 admin, 14 lease and 22 adapter tests.

## Risks and rollback

The reviewer used H2, mocked providers and source inspection. This does not establish live cancellation behavior, actual client file receipt, external use, native MySQL locking, deployment readiness or legal approval. Evidence references and external use still require review. The duplicate check is conservative and requires an unbound extra order with a different transaction and a matching paid purchase. Mixed upgrades remain held for a separate allocation decision. No external operation, scheduling, backup, access setting, UI, mail, data migration or Git history change occurred.

To withdraw, omit the isolated candidate output and undo only the WI041 hunks identified above in coordination with WI040 and WI042. Preserve the prior implementation, other working changes and all original financial and entitlement evidence. Never repeat an unresolved submission to reconstruct a result.
