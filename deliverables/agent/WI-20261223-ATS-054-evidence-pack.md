# Evidence Pack · WI-20261223-ATS-054

## Summary

On December 23, 2026 KST, cr independently reviewed ordinary-mode refund execution and post-refund entitlement correction (#6–9). [Handoff](WI-20261223-ATS-054-handoff.md) · [Approved request](../user/REQ-20261223-ATS-008.md) · [Review summary](../user/WI-20261223-ATS-054-summary.md).

## Scope and DoD

- [x] Cross-check the ordinary React page, admin API, service transitions, original XML and committed data.
- [x] Preserve admin-only access, validate the actor again at mutation time and reject invalid targets and redundant changes.
- [x] Distinguish successful, uncertain and rejected synthetic cancellations. Check stale views and repeat execution.

## Reference documents (Tier 0–2)

The cr handoff follows `.claude/config/context-injection-rules.json` for independent review and local regression.

| Tier | Injected context | Purpose |
|---|---|---|
| 0 | `docs/standards/` core-principles, development-standards, documentation-standards and glossary | Traceable financial records, regression tests and terminology |
| 1 | `docs/policies/` security-policy and quality-gates, `docs/architecture/system-design.md` | Synthetic evidence, scope and paired reports |
| 2 | [Decision entry](../../docs/index.md#current-decision-entry), [operating boundaries](../../docs/current-operations.md), [roadmap](../user/REQ-20261220-ATS-031.md), [prior request](../user/REQ-20261223-ATS-007.md), current REQ above | Ordinary-mode limits |
| 2 | [WI051 evidence](WI-20261223-ATS-051-evidence-pack.md), [summary](../user/WI-20261223-ATS-051-summary.md), `build/wi051/test-results/test`, [stable numbers](../../scripts/validation/sales_held_operations.psv), [refund harness](../../scripts/validation/held-refund/) | Original claim and new verification. No React source edits. |

## Evidence pointers

Windows checkout on main at `bf35a9a66899a2ac6bb9c134e3c814c7697a4565` with concurrent local changes. Original WI051 had 47 passing cases. Its four XML files retain the 20:27 KST write time. The original log SHA-256 still matches `43DC8A3B813F1F7A3088DFEEA9BEE8B47BB15E4D7CE5FE89D84C16B320E58385`. The review counts the same four operations. Refund request and approval (#4–5) remain prerequisites.

[Original route mapping](WI-20261223-ATS-043-evidence-pack.md#L35) · [React operations](../../frontend/src/pages/admin/PaymentOperationsPage.tsx#L1148) · [admin controller](../../src/main/java/com/atstudio/atstudio/controller/AdminPaymentController.java#L220) · [access rule](../../src/main/java/com/atstudio/atstudio/config/SecurityConfig.java#L143).

| Area | Review findings and changes |
|---|---|
| #6 | The HTTP route already required ADMIN. The ordinary transaction previously resolved the actor without the sales policy's current-role check. [Claim](../../src/main/java/com/atstudio/atstudio/service/PaymentRefundTransactionService.java#L72) now always validates the principal and locks the active administrator before reserving the provider call. The result transaction remains separate. |
| #7–9 | [Correction service](../../src/main/java/com/atstudio/atstudio/service/AdminPaymentEntitlementCorrectionService.java#L460) now checks the current administrator under lock for request, approval and execution, including a completed execution readback. This preserves existing role requirements. |
| #7 and #9 | Previously, merely selecting cancellation bypassed the identical-state check, even with an expired or already cancelled agreement. [Local cancellation](../../src/main/java/com/atstudio/atstudio/entity/BillingAgreement.java#L247), [preview](../../src/main/java/com/atstudio/atstudio/dto/payment/AdminPaymentEntitlementCorrectionPreviewResponse.java) and [no-op validation](../../src/main/java/com/atstudio/atstudio/service/AdminPaymentEntitlementCorrectionService.java#L392) now agree about whether cancellation changes anything. |
| #9 | [Execution](../../src/main/java/com/atstudio/atstudio/service/AdminPaymentEntitlementCorrectionService.java#L230) locks the target plan and reruns the ordinary eligibility checks before recording PROCESSING. Under the additional user decision, a deactivated target plan, mismatched member type or elapsed ACTIVE/CANCELLED target date can close an invalid approval. The [failure path](../../src/main/java/com/atstudio/atstudio/service/AdminPaymentEntitlementCorrectionService.java#L251) returns HTTP 200 with FAILED and records the old approval, failure reason and one actor-attributed audit transition. It leaves the payment, refund, entitlement, reservation and agreement intact. |
| #9 paid periods | The [order check](../../src/main/java/com/atstudio/atstudio/service/PeriodCorrection.java) delegates to [SalesPeriodGrant](../../src/salesCandidate/java/com/atstudio/atstudio/service/SalesPeriodGrant.java#L187). It validates a current order under lock before finalizing changed plan eligibility. A current partial refund that shortens access to an elapsed CANCELLED date must pass the paid-period rules as of its recorded approval date in Seoul using the present order and refund evidence. Only failure classification uses that earlier date. Actual entitlement disposition still uses today's rules. Historical corrections, full refunds with EXPIRED targets and unchanged end dates follow the paid-period rules. |

The fixed codes are `TARGET_PLAN_INACTIVE`, `TARGET_USER_TYPE_MISMATCH` and `TARGET_EXPIRY_ELAPSED`. The UI checks [the returned status](../../frontend/src/pages/admin/PaymentOperationsPage.tsx#L1488), shows the failure message and code, and keeps execution disabled on the failed row. A replacement requires a new valid preview, request and separate approval. No automatic retry, closure of an uncertain outcome or added permission was introduced.

### Test changes

- [JPA refund regressions](../../src/test/java/com/atstudio/atstudio/service/PaymentRefundResilienceIntegrationTest.java#L454) check a stale admin role before the provider call, a definitive refusal that releases the reserved balance and a repeat after success that never reaches the provider. An existing service recovery test explicitly uses the same key twice after a simulated timeout. The browser only rereads an uncertain result.
- [Correction tests](../../src/test/java/com/atstudio/atstudio/service/AdminPaymentEntitlementCorrectionServiceTest.java#L220) check the actor on the three writes, invalidated plans and dates, and [an expired agreement](../../src/test/java/com/atstudio/atstudio/service/AdminPaymentEntitlementCorrectionServiceTest.java#L793). Tests cover stale snapshots, pending orders, agreement drift, lock failure, idempotent success, and a simulated period policy. [Candidate H2 tests](../../src/salesCandidateTest/java/com/atstudio/atstudio/service/SalesLicenseEvidenceTest.java#L599) combine actual order and entitlement SQL with mocked application repositories. They check an elapsed partial refund, a full refund with an earlier EXPIRED target, unresolved evidence and a historical period.
- [Gradle fixture](../../scripts/validation/held-refund/fixture.gradle), [Spring and JDBC](../../scripts/validation/held-refund/HeldRefundTest.java#L128) and [Chrome](../../scripts/validation/held-refund/screens.cjs#L81) isolate assets and recreate the application and H2 state between scenarios.

## Commands and outputs

Run from the repository root with installed Chrome, frontend dependencies, local Playwright and the offline Gradle cache. Use a fresh child directory for each attempt.

```powershell
node --check scripts/validation/held-refund/screens.cjs
$env:PLAYWRIGHT_MODULE = (Get-Item "$env:LOCALAPPDATA/npm-cache/_npx/*/node_modules/playwright/package.json" | Select-Object -First 1).DirectoryName
$dir = 'build/wi054-' + (Get-Date -Format 'yyyyMMddHHmmss')
New-Item -Path $dir -ItemType Directory | Out-Null
(Get-Content -Encoding utf8 -Raw scripts/validation/held-refund/fixture.gradle).Replace('build/wi051',$dir) | Set-Content -Encoding utf8NoBOM "$dir/fixture.gradle"
$m = [Threading.Mutex]::new($false, 'Local\ATStudioHeldBrowser')
$null = $m.WaitOne()
try {
    .\gradlew.bat --offline --max-workers=1 --console=plain -I "$dir/fixture.gradle" test *> "$dir/trial.log"
} finally {
    $m.ReleaseMutex()
    $m.Dispose()
}
```

For the sales source set, use another fresh directory and the same mutex around Gradle. The local `build/wi054-sales/fixture.gradle` contains only this redirect and test environment allowlist.

```powershell
$dir = 'build/wi054-sales-' + (Get-Date -Format 'yyyyMMddHHmmss')
New-Item -Path $dir -ItemType Directory | Out-Null
@"
gradle.rootProject { root ->
    root.afterEvaluate {
        root.layout.buildDirectory.set(root.layout.projectDirectory.dir('$dir'))
        root.tasks.named('test') {
            def pass = ['PATH', 'SystemRoot', 'WINDIR', 'TEMP', 'TMP', 'USERPROFILE', 'APPDATA', 'LOCALAPPDATA']
            setEnvironment(System.getenv().findAll { key, value -> pass.any { it.equalsIgnoreCase(key) } })
        }
    }
}
"@ | Set-Content -Encoding utf8NoBOM "$dir/fixture.gradle"
$m = [Threading.Mutex]::new($false, 'Local\ATStudioHeldBrowser')
$null = $m.WaitOne()
try {
    .\gradlew.bat --offline --max-workers=1 --console=plain -PsalesCandidate=true -I "$dir/fixture.gradle" test --tests '*SalesLicenseEvidenceTest' *> "$dir/trial.log"
} finally {
    $m.ReleaseMutex()
    $m.Dispose()
}
```

## Tests

Node syntax passed. Local logs and test XML remain under separate ignored build directories.

| Directory under `build/` | Outcome |
|---|---|
| wi054-red | Five failures on the previous implementation. Three invalid target cases and a stale refund actor produced no rejection. The correction request reached the unstubbed save and raised a null result error instead of the expected access rejection. This single pre-fix failure did not exercise subsequent approval or execution assertions. |
| wi054-unit | Compilation stopped during concurrent WI055 changes to the incident test signature. The owner synchronized the test. |
| wi054-final | Compilation stopped on an incorrect test fixture accessor added for definitive rejection. Changed to `subscriptionPaymentID()`. |
| wi054-verified | December 23, 20:41–20:43 KST, 2m 4s. All 55 passed, zero failures, errors or skips. See `test-results/test/TEST-*.xml` and `trial.log` SHA-256 `DA66EFDABFA028D9811F2224CE068152706BAE8ACED65C6909F932579CA7E664`. |
| wi054-approved | Intermediate policy verification at 20:48–20:51 KST. All 59 passed. This run preceded the paid-period extension. Exclude both intermediate passing runs from the final totals. |
| wi054-ordinary | Final ordinary run, December 23, 20:52–20:55 KST, 2m 58s. All 64 passed. Log SHA-256 `B32326E3A403C5EB45F734FBBBAEE88086721D79B5A5E44FCC7CFFD0711B1559`. |
| wi054-sales | Final candidate source set, December 23, 20:55–20:56 KST, 37s. All 40 passed. Log SHA-256 `C43DED30A9C86FA189CB2D390C18933A3E988560C50BBD9C6596388C33E46FF2`. |

The final JUnit reports are in the two final directories under `test-results/test/TEST-*.xml`. Zero failures, errors or skips.

| Suite | Passed | Seconds |
|---|---:|---:|
| HeldRefundTest | 3 | 144.570 |
| AdminPaymentEntitlementCorrectionServiceTest | 31 | 1.305 |
| AdminPaymentRefundServiceTest | 13 | 0.295 |
| PaymentRefundResilienceIntegrationTest | 17 | 3.594 |
| SalesLicenseEvidenceTest (candidate only) | 40 | 6.339 |

Chrome 159.0.8154.108 ran the ordinary React bundle on loopback port 19451 against Spring on a random loopback port and in-memory H2. Each run used one synthetic 9,900 KRW payment. JDBC verified 32 checkpoints including repeated setup.

- Invalidated approval, 10 checks. [The browser](../../scripts/validation/held-refund/screens.cjs#L138) requested a different plan, then the fixture deactivated only that synthetic target after approval. The execution response returned FAILED with TARGET_PLAN_INACTIVE and an error toast. The success toast was absent. The original row retained its approval, failure reason and audit actor. A new correction on the original plan moved from REQUESTED to APPROVED under a different ID. Reload showed the old row disabled and the new one ready for execution. The replacement was deliberately left unexecuted to check that approval alone does not alter rights. The original payment, single successful refund, subscription, pending change and agreement stayed intact.
- Success, 14 checks. One cancellation succeeded. The original payment, active subscription, yearly reservation and agreement remained until correction execution. Duplicate creation returned 409 and stale approval 400. Execution expired the grant, removed the reservation and cancelled only the local agreement. The two stale execution views made GET requests only. An identical preview after reload disabled creation. Eight audit events were checked in order.
- Timeout, eight checks. One simulated provider exception produced HTTP 200 and PENDING_PROVIDER_CONFIRMATION with no completion timestamp or provider success reference. Manual refresh and the stale tab each reread the same refund. The reservation left no refundable balance. The correction preview was ineligible. Four events ended with a pending audit, one cancellation attempt, no correction and no grant or agreement change. Browser teardown left no temporary web directory or listener on 19451.

The candidate test used a previously valid partial cancellation with a shortened end in the past. Missing approval time and uncertain refund evidence prevented final classification. Once the synthetic records matched, the original request failed with the elapsed code and no paid-period decision was inserted. An EXPIRED replacement passed the paid-period preview. A separate full refund with a valid past EXPIRED date still recorded its entitlement decision. The historical case left the current period untouched.

## Risks and rollback

The three browser cases use one synthetic administrator per isolated case. No decision about separation of duties was made. Wrong confirmation phrases and stale tabs exercise browser guards. The duplicate request and approval cases reach the server. Definitive provider rejection and actor changes are service tests. The local agreement retains synthetic key material. No live cancellation, provider lookup, key deletion or delivery occurred.

Keep sales writes held. Preserve unresolved provider outcomes, changed owner or grant snapshots, lock errors and authorization failures for reconciliation. The candidate trial uses synthetic local fixtures and no sales archive, release deployment, production MySQL or external provider. The historical order and full refund scenarios check the period policy directly. Only ordinary-mode scenarios exercise Chrome. Approval requires a separate action, and the tests use the same operator for that action.

To withdraw this work, reverse only the WI054 changes in the six product files, three service test files and three harness files linked above. Preserve the WI051 harness and historical evidence, concurrent work and all existing restrictions. The synthetic database ends with each test context. No schema migration or operational rollback is required.
