# Evidence Pack · WI-20261223-ATS-062

## Summary

2026-12-23 KST · cr · Windows working tree on main at bf35a9a66899a2ac6bb9c134e3c814c7697a4565 with earlier uncommitted work. Independently reviewed member operation 2 and ADMIN operations 10–12. Verified corrections locally with synthetic data.

## Scope and DoD

- [x] Bound both displayed amounts to the planned change. Kept the original paid period and deferred a requested cycle switch.
- [x] Rechecked the actor, approval target, snapshots, unresolved payment and correction outcomes. Checked the conditional notice registration and unchanged payment count.
- [x] Applied the user decision for sales repairs. Restore only the current paid plan, cycle and expiry. Leave status, pending change, agreement and all paid evidence untouched.
- [x] Kept sales trial restrictions, B2 deployment, download controls and schedules unchanged. WI065 owns the shared inventory and final route checks.

## Reference documents

[Generated handoff](WI-20261223-ATS-062-handoff.md) · [approved review](../user/REQ-20261223-ATS-010.md) · cr review and regression tests under .claude/config/context-injection-rules.json.

| Tier | Pointers and use |
| --- | --- |
| 0 | AGENTS.md and docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md for authority and traceability |
| 1 | docs/policies/{security-policy,quality-gates}.md and docs/architecture/system-design.md for isolation and delivery |
| 2 | docs/index.md, docs/current-operations.md, docs/standards/frontend-standards.md, .agents/skills/react-best-practices/AGENTS.md, REQ-20261220-ATS-031 and REQ-20261223-ATS-009/010. [WI057](WI-20261223-ATS-057-evidence-pack.md), [WI058](WI-20261223-ATS-058-evidence-pack.md), WI059–060 and [WI061](WI-20261223-ATS-061-evidence-pack.md) establish prior scope. Recounted 98 old ordinary executions from 11 WI058 XML reports. Used scripts/validation/sales_held_operations.psv and the WI058 fixture. |

## Evidence pointers

- [HTTP entry](../../src/main/java/com/atstudio/atstudio/controller/UserSubscriptionController.java#L46), dto/subscription/ChangeSubscriptionRequest.java, [preview](../../src/main/java/com/atstudio/atstudio/service/UtilService.java#L159), [plan](../../src/main/java/com/atstudio/atstudio/service/UserSubscriptionService.java#L135) and [claim](../../src/main/java/com/atstudio/atstudio/service/PaymentCommandTransactionService.java#L92). The sales preview uses one Seoul day. The web endpoint outside B2 requires both amounts for a different plan or cycle. A package-local Java overload retains the existing direct service calls. Older web clients must reload. The ordinary amount check now includes unversioned offers. A new claim and price consent use the same transaction. Only a committed claim can reach a provider. Activation and unresolved renewal checks precede new attempts. Inactive scheduled plans stop both claim and authorization. The ordinary three-day access grace and sales paid-end rules remain distinct.
- [Member page](../../frontend/src/pages/subscriber/SubscriptionManagePage.tsx#L825), frontend/src/api/userSubscriptions.ts and [Chrome assertions](../../scripts/validation/held-subscription/screens.cjs). Checked both next amount and immediate amount including zero. A rejected amount prompts a fresh preview. Preserve uncertain results for reconciliation.
- [Correction service](../../src/main/java/com/atstudio/atstudio/service/AdminSubscriptionCorrectionService.java#L193), repository/{UserSubscriptionRepository,PaymentOrderRepository}.java and [failure audit](../../src/main/java/com/atstudio/atstudio/service/AdminOperationAuditService.java#L71). Read the owner ID before locking instead of caching an unlocked subscription. Approval and execution compare locked targets, snapshots and unresolved provider orders. A terminal invalid target saves a FAILED audit in the same transaction. Unknown, stale or unauthorized actions do not force failure closure. Repeated terminal execution requires a current ADMIN and does not publish again.
- [Sales checks](../../src/salesCandidate/java/com/atstudio/atstudio/service/SalesOrderEvidence.java#L126) via service/OrderEvidence.java require one current grant, positive matching DONE order and payment, agreement date, entitlement and license evidence. Missing, overlapping, refunded or unproven periods do not permit a repair. A zero-cost upgrade alone does not establish a positive paid repair target. No new period or modification to sales evidence. The isolated [sales integration case](../../src/salesCandidateTest/java/com/atstudio/atstudio/service/SalesOrderEvidenceIntegrationTest.java#L1098) explicitly wires sales beans and verifies the grant, renewal date and pending choice after restoration. No license issuance or future renewal was needed for this check.
- [ADMIN dialog](../../frontend/src/pages/admin/UserSubscriptionCorrectionModal.tsx#L204) checks targets across responses, offers only the three repair inputs plus reason for integrated preview, reports terminal failure and keeps the write controls held. Updated [API](../../docs/design/api-spec.md#general-subscription-correction) and [schema guidance](../../docs/design/db-schema.md#L312). No DDL.

## Commands and outputs

Use PowerShell 7 at the repository root. Preserve the original reports. The two temporary init scripts below are local artifacts. To reconstruct the ordinary script, copy scripts/validation/held-subscription/fixture.gradle into a fresh output directory, redirect build/wi058 and add exact test filters for service.UtilServiceTest, service.SubscriptionMutationFenceIntegrationTest, controller.UserSubscriptionControllerTest and security.SalesCandidateJourneyIntegrationTest under com.atstudio.atstudio. For sales use the WI058 sales init script with its environment allowlist and a fresh build directory. The following replay uses the retained scripts with new output paths.

```powershell
$env:PLAYWRIGHT_MODULE = (Get-Item "$env:LOCALAPPDATA/npm-cache/_npx/*/node_modules/playwright/package.json" | Select-Object -First 1).DirectoryName
foreach ($name in 'ordinary','sales-final') {
    $old = "build/wi062-$name"
    $next = "$old-replay"
    New-Item -ItemType Directory $next -ErrorAction Stop | Out-Null
    (Get-Content -Raw "$old/fixture.gradle").Replace($old,$next) | Set-Content -Encoding utf8NoBOM "$next/fixture.gradle"
}
$mutex = [Threading.Mutex]::new($false,'Local\ATStudioHeldBrowser')
try {
    $null = $mutex.WaitOne()
    .\gradlew.bat --offline --max-workers=1 --console=plain -I build/wi062-ordinary-replay/fixture.gradle test
    if ($LASTEXITCODE) { throw 'ordinary checks failed' }
    .\gradlew.bat --offline --max-workers=1 --console=plain -I build/wi062-sales-final-replay/fixture.gradle -PsalesCandidate=true test --tests '*SalesOrderEvidenceIntegrationTest.salesCorrectionRestoresOnlyTheCurrentPaidPeriod' --tests '*SalesOrderEvidenceIntegrationTest.paidUpgradeKeepsPeriodAndChangesCycleOnlyAtRenewal' --tests '*SalesOrderEvidenceIntegrationTest.zeroUpgradeOnlyAfterSelectionAndWithoutCharge' --tests '*SalesOrderEvidenceIntegrationTest.retriesDoNotExtendAccessAndThirdDeclineStops' --tests '*SalesOrderEvidenceIntegrationTest.acceptedIncreaseSettlesOnceAndBindsNewPeriod' --tests '*SalesOrderEvidenceIntegrationTest.recoveryOnLastRetryDayKeepsAnchorAndOnlyOneNewGrant' --tests '*SalesOrderEvidenceIntegrationTest.retryReconciliationRequiresActualFailedOrderAndDateWindow' --tests '*SalesBillingNoticeTest.retryDoesNotExtendPaidAccessOrChangeTrialCopy'
    if ($LASTEXITCODE) { throw 'sales checks failed' }
} finally {
    $mutex.ReleaseMutex()
    $mutex.Dispose()
}
Set-Location frontend
$files = @('src/pages/admin/UserSubscriptionCorrectionModal.tsx','src/pages/admin/UserSubscriptionManagePage.test.tsx','src/pages/subscriber/SubscriptionManagePage.tsx','src/pages/subscriber/SubscriptionManagePage.test.tsx','src/api/userSubscriptions.ts','src/test/coverage/adminSubscriberGaps.coverage.test.tsx')
.\node_modules\.bin\prettier.cmd --check @files
.\node_modules\.bin\eslint.cmd @files --max-warnings 0
.\node_modules\.bin\vitest.cmd run src/pages/admin/UserSubscriptionManagePage.test.tsx src/pages/subscriber/SubscriptionManagePage.test.tsx src/test/coverage/adminSubscriberGaps.coverage.test.tsx
.\node_modules\.bin\tsc.cmd --noEmit
```

## Tests

| Final local output under build/ | Result |
| --- | --- |
| wi062-ordinary/test-results/test | 146/146 in 15 XML suites. ADMIN 40, upgrade 27, renewal 16, user service 21, mutation fencing 10, utility 17, controller 12, synthetic ordinary journey 1, Chrome 2. No failures, errors or skips. |
| wi062-ordinary/run.log | Chrome 159.0.8154.108 loopback to Spring and H2. YEARLY, UPGRADED, DOWNGRADE, REQUESTED, APPROVED and SUCCEEDED twice. Each run had one 8,700 KRW simulated upgrade, no additional correction charge, one correction success audit and either one or zero queued correction notices with billing mail on or off. |
| wi062-sales-final/test-results/test | 11/11 in two XML suites. Ten SalesOrderEvidenceIntegrationTest executions and one SalesBillingNoticeTest. No failures, errors or skips. Includes sales paid restoration, positive and zero upgrades, consent, declines, retry reconciliation and recovery. |
| wi062-ui/final*.log, wi062-ui/typecheck.log | 139/139 in three Vitest files, including the cross-screen coverage fixture. Six changed TypeScript files passed Prettier and ESLint. Local tsc --noEmit exit 0. Scoped git diff --check passed with CRLF warnings. |

Historical attempts remain separate. The three pre-fix cases in wi062-red all failed to reject a stale unversioned amount, an inactive scheduled target just before provider submission and a demoted actor repeating a completed correction. In wi062-green, 101 of 102 passed. Updated the old actor lookup expectation from one to two for an execution and replay. wi062-sales-focus passed the paid restoration case. wi062-sales compilation stopped on a duplicate evidence field in UtilService. Reused the existing sales indicator. wi062-small passed the two isolated regressions. wi062-ui/first.log recorded 11 failures from mismatched pending-state or account fixtures. Corrected these and the no-op preview fixture in adminSubscriberGaps after a separate cross-screen failure. wi062-ui/second.log passed 138 before the additional stale-quote case. Only final outputs count.

## Risks and rollback

Neither trial exposes these writes. No deployed application, production MySQL lock behavior, packaging, live provider, actual mail delivery, pilot or operating schedule was tested or changed. Reconciliation of an unresolved or stale correction still requires review. Positive payment evidence is required for sales restoration. Keep unsupported cases held. To roll back, reverse only the WI062 changes in the linked service, repository, DTO, controller, UI, documentation, adjacent tests and browser fixture. Retain WI058 work, historical evidence, all order and audit records and both route restrictions. WI065 reconciles shifted line references and shared checks.
