# Evidence Pack — WI-20261223-ATS-058

## Summary

2026-12-23 KST · se · local working tree on main at bf35a9a. Verified ordinary plan/cycle changes and general administrator corrections separately from sales renewal policy.

## Scope / DoD Check

- Member #2 and administrator #10–12 use the ordinary UI and Spring API with synthetic H2 data. The only injected browser-test doubles are outbound Toss and mail transports.
- Inactive targets are rejected during change planning and new charge claims. The administrator notice, preview and confirmation describe conditional notification registration.
- Trial restrictions remain in place. No real charge, delivery, deployment, PC trial, downloads or external services.

## Reference Documents (Tier 0-2)

[Handoff and injected references](WI-20261223-ATS-058-handoff.md) · [Approved request](../user/REQ-20261223-ATS-009.md) · [WI057](../user/WI-20261223-ATS-057-summary.md) · [WI054](WI-20261223-ATS-054-evidence-pack.md)

| Tier | Injected context | Use |
| --- | --- | --- |
| 0 | Core principles, documentation and development standards, glossary | Scope, code and evidence |
| 1 | Security policy, quality gates, system design | Local-only testing and separated outputs |
| 2 | Current decision entry, current operations, React guidance, REQ031/008/009, WI051–057, held operations | Operating boundaries and expected outcomes |

## Evidence Pointers

- [Fixture](../../scripts/validation/held-subscription/fixture.gradle), [Chrome](../../scripts/validation/held-subscription/screens.cjs) and [Spring/JDBC](../../scripts/validation/held-subscription/HeldSubscriptionTest.java) use loopback ports 19458 and a random Spring port, in-memory H2 and temporary storage. Offline installed Chrome and Playwright only. The UI drives each of the three PUTs and three correction POSTs, plus login and preview. The test asserts HTTP status and checks persistent state before continuing.
- [Planning](../../src/main/java/com/atstudio/atstudio/service/UserSubscriptionService.java#L167) and [charge claim](../../src/main/java/com/atstudio/atstudio/service/PaymentCommandTransactionService.java#L129) now reject inactive targets. Existing provider-success reconciliation remains separate from new charge claims.
- [Upgrade tests](../../src/test/java/com/atstudio/atstudio/service/SubscriptionUpgradeCommandIntegrationTest.java#L440) cover a missing revision, mismatched revision or amount, accepted PLAN_SELECTION, inactive target, concurrent duplicate and unresolved provider result. [Zero difference](../../src/test/java/com/atstudio/atstudio/service/UserSubscriptionServiceTest.java#L420) is a service unit test. The ordinary UI sends price evidence when a price revision exists. This does not verify concurrent unversioned catalog edits.
- [Scheduled renewal](../../src/test/java/com/atstudio/atstudio/service/RecurringRenewalCommandIntegrationTest.java#L364) checks yearly downgrade at 79,000 KRW, advance by one year only on success and retained monthly plan and pending choice on decline. Original due date and next-day retry are checked separately from ordinary access grace.
- [Correction tests](../../src/test/java/com/atstudio/atstudio/service/AdminSubscriptionCorrectionServiceTest.java) cover actor demotion at all stages, reason, duplicates, stale grant or agreement and unresolved payment. [Dialog](../../frontend/src/pages/admin/UserSubscriptionCorrectionModal.tsx#L823) and [confirmation test](../../frontend/src/pages/admin/UserSubscriptionManagePage.test.tsx#L419) align with [conditional publication](../../src/main/java/com/atstudio/atstudio/service/AdminSubscriptionCorrectionService.java#L327).
- [SalesDomain](../../src/main/java/com/atstudio/atstudio/config/SalesDomain.java) activates [SalesOrderEvidence](../../src/salesCandidate/java/com/atstudio/atstudio/service/SalesOrderEvidence.java#L21) in the sales archive. The [ordinary grace branch](../../src/main/java/com/atstudio/atstudio/service/PaymentCommandTransactionService.java#L687) requires absent evidence. [Sales renewal tests](../../src/salesCandidateTest/java/com/atstudio/atstudio/service/SalesOrderEvidenceIntegrationTest.java#L1126) check unchanged paid end on all three declines, suspension and a single grant on successful recovery at the last retry day.

## Commands & Outputs

From repository root in PowerShell 7, use a fresh local output directory for each replay. The sales redirect uses the same environment allowlist as WI054. Keep the two Gradle runs serialized.

```powershell
$env:PLAYWRIGHT_MODULE = (Get-Item "$env:LOCALAPPDATA/npm-cache/_npx/*/node_modules/playwright/package.json" | Select-Object -First 1).DirectoryName
New-Item -ItemType Directory -Force build/wi058-sales | Out-Null
@'
gradle.rootProject { root ->
    root.afterEvaluate {
        root.layout.buildDirectory.set(root.layout.projectDirectory.dir('build/wi058-sales'))
        root.tasks.named('test') {
            def pass = ['PATH', 'SystemRoot', 'WINDIR', 'TEMP', 'TMP', 'USERPROFILE', 'APPDATA', 'LOCALAPPDATA']
            setEnvironment(System.getenv().findAll { key, value -> pass.any { it.equalsIgnoreCase(key) } })
        }
    }
}
'@ | Set-Content -Encoding utf8NoBOM build/wi058-sales/fixture.gradle
$m = [Threading.Mutex]::new($false, 'Local\ATStudioHeldBrowser')
try {
    $null = $m.WaitOne()
    .\gradlew.bat --offline --max-workers=1 --console=plain -I scripts/validation/held-subscription/fixture.gradle test
    if ($LASTEXITCODE) { throw 'ordinary checks failed' }
    .\gradlew.bat --offline --max-workers=1 --console=plain -I build/wi058-sales/fixture.gradle -PsalesCandidate=true test --tests '*SalesOrderEvidenceIntegrationTest.retriesDoNotExtendAccessAndThirdDeclineStops' --tests '*SalesOrderEvidenceIntegrationTest.acceptedIncreaseSettlesOnceAndBindsNewPeriod' --tests '*SalesOrderEvidenceIntegrationTest.recoveryOnLastRetryDayKeepsAnchorAndOnlyOneNewGrant' --tests '*SalesOrderEvidenceIntegrationTest.retryReconciliationRequiresActualFailedOrderAndDateWindow' --tests '*SalesBillingNoticeTest.retryDoesNotExtendPaidAccessOrChangeTrialCopy'
    if ($LASTEXITCODE) { throw 'sales checks failed' }
} finally {
    $m.ReleaseMutex()
    $m.Dispose()
}
Set-Location frontend
$files = @('src/pages/admin/UserSubscriptionCorrectionModal.tsx','src/pages/admin/UserSubscriptionManagePage.test.tsx')
.\node_modules\.bin\prettier.cmd --check @files
.\node_modules\.bin\eslint.cmd @files
.\node_modules\.bin\vitest.cmd run src/pages/admin/UserSubscriptionManagePage.test.tsx src/pages/subscriber/SubscriptionManagePage.test.tsx
```

## Tests

- Frontend 111/111 across two files. ESLint passed. Prettier flagged both files initially, then passed after formatting.
- First ordinary browser run passed with mail disabled. Second run passed mail enabled and inactive target checks but failed a new ordinary renewal assertion. It expected the paid end to equal the ordinary access end. The existing ordinary implementation extends access three days. Corrected only the test expectation and added due and retry date checks. Local logs under build/wi058/run1.log and run2.log.
- Final ordinary run passed 98/98 across 11 XML suites under build/wi058/test-results/test. Counts were 37 correction, 23 upgrade, 15 renewal, 21 user service and 2 Chrome 159.0.8154.108 journeys. Each recorded YEARLY, UPGRADED, DOWNGRADE, REQUESTED, APPROVED and SUCCEEDED in build/wi058/run3.log. One 8,700 KRW synthetic charge, no period reset, one successful correction audit, pending change cleared and agreement cancelled locally. Correction mail pending count was 1 enabled and 0 disabled.
- Separate sales candidate run passed 8/8 under build/wi058-sales/test-results/test, 7 order evidence cases with explicit SalesOrderEvidence test configuration and one notice case. Zero failures, errors or skips in either final Gradle run. This tests the sales domain service, not release startup or trial route availability.

## Risks / Rollback

No provider, inbox, MySQL, production archive or deployed environment was exercised. Only local sales candidate tests represent sales retry behavior. No claim about deactivating a plan after it was already scheduled. To roll back, revert only these changes in the two services, two Java tests and two React files, and remove the opt-in held-subscription fixture. Preserve historical test evidence. No persistent schema or production data change.
