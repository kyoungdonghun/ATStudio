# Evidence Pack: WI-20261223-ATS-055

December 23, 2026 KST · qa-integ · [REQ008](../user/REQ-20261223-ATS-008.md) · [handoff](WI-20261223-ATS-055-handoff.md) · [user summary](../user/WI-20261223-ATS-055-summary.md)

## Summary and scope

Independent review of ordinary ADMIN operations 13, 14 and 16 found an unchecked payment key, an alias gap in missing-evidence reconciliation and stale incident writes. Corrected the local application, exercised the three paths through Chrome and verified committed H2 effects.

- [x] Reconcile the WI052 claims with source, three original JUnit reports, expected roles and accounting policy.
- [x] Reproduce wrong-key acceptance and stale update success, fix the defects, then retest conflicting identifiers, aliases, day boundaries, recovery and concurrent edits.
- [x] Preserve historical evidence, schema, access restrictions and unrelated work. Hand results to WI057.

## Reference documents

The handoff uses `.claude/config/context-injection-rules.json` for qa-integ review and regression testing.

| Tier | Inputs | Purpose |
| --- | --- | --- |
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` | Scope, source traceability, testing and two reports |
| 1 | `docs/policies/{security-policy,quality-gates}.md`, `docs/architecture/system-design.md` | ADMIN responsibilities, local test boundaries and evidence |
| 2 | [Decision entry](../../docs/index.md#current-decision-entry), [operating limits](../../docs/current-operations.md), [REQ031](../user/REQ-20261220-ATS-031.md), [REQ007](../user/REQ-20261223-ATS-007.md), REQ008 | Ordinary application only, no sales opening |
| 2 | [WI052 summary](../user/WI-20261223-ATS-052-summary.md), [evidence](WI-20261223-ATS-052-evidence-pack.md), `build/wi052/test-results/test`, [operation inventory](../../scripts/validation/sales_held_operations.psv#L14), [fixture](../../scripts/validation/held-settle) | Prior 50 passes and seven database checks |
| 2 | `.agents/skills/react-best-practices/AGENTS.md`, `docs/standards/frontend-standards.md`, [payment policy §7.3](../../docs/design/payment-refund-receipt-settlement-policy.md#73-settlement-reconciliation), [runbook](../../docs/design/payment-operations-runbook.md#admin-incident-workflow) | UI and domain expectations |

## Evidence pointers

Local Windows checkout `main` at `bf35a9a66899a2ac6bb9c134e3c814c7697a4565` plus concurrent work. These were ordinary local sources, without a release build or deployment. The original WI052 XML SHA-256 prefixes remained `558941D811D2` (browser), `4D26938620FC` (incident) and `DEC4FF4C37F8` (settlement). WI055 uses a separate `build/wi055` directory.

Backend paths below are relative to `src/main/java/com/atstudio/atstudio/`.

- [AdminPaymentSettlementRowTransactionService](../../src/main/java/com/atstudio/atstudio/service/AdminPaymentSettlementRowTransactionService.java#L155) compares provider, supplied key, linked order and readiness before classifying an imported row. The optional-key path stays valid. The existing `importSettlementsFallsBackToProviderPaymentKey` test requires fallback for an unknown order alias. A known contradictory order or missing linked order is flagged. Mismatch messages omit raw keys.
- [PaymentSettlementRepository](../../src/main/java/com/atstudio/atstudio/repository/PaymentSettlementRepository.java#L24) and the row service at line 72 retain the same-order provider-evidence rule, including mismatch rows. A matched non-system row linked to the payment also counts when an alias differs. The date calculation was unchanged. [Settlement contract](../../docs/design/payment-settlement-import-design.md#5-row-validation-and-canonicalization) records the distinction.
- [AdminPaymentIncidentService](../../src/main/java/com/atstudio/atstudio/service/AdminPaymentIncidentService.java#L43), `repository/PaymentReconciliationIncidentRepository.java`, `controller/AdminPaymentController.java`, `dto/payment/AdminUpdatePaymentReconciliationIncidentRequest.java`, [response](../../src/main/java/com/atstudio/atstudio/dto/payment/AdminPaymentReconciliationIncidentResponse.java#L81) and `common/exception/BUSINESS_ERROR.java` implement a write lock, snapshot comparison, mutation and audit in one transaction. The revision includes ID, update time, status, detection count and note. This detects note changes even when DATETIME precision is one second. Flush and refresh return database precision. No migration.
- [PaymentOperationsPage](../../frontend/src/pages/admin/PaymentOperationsPage.tsx#L962) and `frontend/src/api/admin.ts` send the revision, warn and reload once after a conflict. [API contract](../../docs/design/api-spec.md#admin-incident-updates) requires `expectedRevision` for success. Older tabs need a refresh. A missing or stale snapshot returns 409. A value longer than 64 characters fails size validation.
- Updated `src/test/java/com/atstudio/atstudio/{controller/AdminPaymentControllerTest,service/AdminPaymentIncidentServiceTest,service/AdminPaymentSettlementServiceTest}.java`, `frontend/src/{api/adminContracts.test.ts,pages/admin/PaymentOperationsPage.test.tsx,test/coverage/adminSubscriberGaps.coverage.test.tsx}` and all three [fixture files](../../scripts/validation/held-settle).

## Commands and results

Use cached dependencies, installed Chrome, Node and JDK 17. Run from the repository root in PowerShell. All Gradle runs held the same named mutex and used one offline worker.

```powershell
$env:PLAYWRIGHT_MODULE = (Get-Item "$env:LOCALAPPDATA/npm-cache/_npx/*/node_modules/playwright/package.json" | Select-Object -First 1).DirectoryName
node --check scripts/validation/held-settle/screens.cjs
$mutex = [System.Threading.Mutex]::new($false, 'Local\ATStudioHeldBrowser')
$locked = $false
try {
    $locked = $mutex.WaitOne([TimeSpan]::FromMinutes(12))
    if (!$locked) { throw 'Browser fixture is busy' }
    .\gradlew.bat --offline --console=plain --max-workers=1 -I scripts/validation/held-settle/fixture.gradle test
} finally {
    if ($locked) { $mutex.ReleaseMutex() }
    $mutex.Dispose()
}
python -B scripts/validation/sales_held_workflows.py
python -B scripts/validation/test_sales_held_workflows.py
Set-Location frontend
$tests = @('src/api/adminContracts.test.ts','src/test/coverage/adminSubscriberGaps.coverage.test.tsx','src/pages/admin/PaymentOperationsPage.test.tsx')
$files = $tests + @('src/api/admin.ts','src/pages/admin/PaymentOperationsPage.tsx')
node_modules\.bin\prettier.cmd --check @files
node_modules\.bin\eslint.cmd @files --max-warnings 0
node_modules\.bin\tsc.cmd --noEmit
node_modules\.bin\vitest.cmd run --maxWorkers=1 @tests
```

### Attempts retained under `build/wi055`

| Run | Observation |
| --- | --- |
| `before-203733.log` | 2/2 failed on purpose-built regressions. A stale OPEN edit after resolution returned 200. The CSV test returned three matches including a wrong key. Its initial expectation also rejected an unknown alias, which the prior fallback test explicitly accepts. The corrected negative case uses an existing different order. |
| `after-204323.log` | 101/103 passed. The browser captured the automatic OPEN refresh instead of the requested RESOLVED list. The orderless test lacked an explicit empty alias lookup in its strict repository mock. Corrected the GET predicate and stub. Intermediate XML retained in `after-204323/`. |
| `focused-204512.log` | Both failed tests passed in isolation with a fresh H2 database. XML retained in `focused-204512/`. |
| `final-204639.log`, `test-results/test/TEST-*.xml` | 20:46–20:47 KST. 103/103 passed in 57 seconds, zero errors or skipped. The final lost-reply file included a normal order and a conflicting key side by side. |
| `frontend.log`, `frontend-final.log` | First pair of suites passed 30 tests. TypeScript identified one older page fixture missing the new revision. After synchronizing it, all 148 tests in three suites passed, plus type checking, ESLint and Prettier on the targeted files. |

Final JUnit breakdown was AdminPaymentControllerTest 20, SettlementBrowserTest 1, AdminPaymentIncidentServiceTest 2, AdminPaymentSettlementImportIntegrationTest 8, AdminPaymentSettlementServiceTest 50, PaymentReconciliationIncidentServiceTest 10 and PaymentSettlementCsvParserTest 12. The import integration suite covers repeated operation keys and concurrent import ownership. Non-admin request tests rejected all three operations before service invocation. Static inventory checks passed for 37 rows, 36 UI call sites, 37 service markers and three counterexample tests. Static checks cannot establish live sales-mode behavior.

### Eleven committed JDBC checks

[Chrome actions](../../scripts/validation/held-settle/screens.cjs#L72) ran on Chrome 159.0.8154.108. The [random-port Spring fixture](../../scripts/validation/held-settle/SettlementBrowserTest.java#L36) used in-memory H2, temporary storage, inert mail and provider transports and two historical synthetic payments. [JDBC assertions](../../scripts/validation/held-settle/SettlementBrowserTest.java#L134) ran after the HTTP transactions.

| Checkpoint | Browser and database result |
| --- | --- |
| CSV | 200. One alias matched payment 1, one three-decimal amount failed. One attempt, one settlement and one audit. |
| DUPLICATE | 200. The same valid row under a fresh operation key added an attempt only. |
| INVALID_RANGE | 400. Inverted dates caused no write. |
| END_OF_DAY | 200. The last microsecond of the selected day counted as one existing match. The next midnight stayed outside. |
| GAP | 200. Default period included both payments. Only payment 2 received a missing-provider row and audit. |
| REPEATED | 200. Both skipped, no additional evidence. |
| RECOVERED | The harness dropped the real 200 response after Spring processed the file. A single same-key GET returned COMPLETED with two imported rows. The UI and H2 showed one direct MATCHED and one MISMATCHED. Three attempts, four settlement rows and four audits overall. |
| RESOLVED | 200. A pre-existing incident moved OPEN to RESOLVED. The new GET revision equaled the PUT response revision. |
| STALE | 409. A previously opened tab could not reopen the incident. A fresh OPEN list was empty. Five audits remained. |
| EDITED | Two tabs submitted the same note change against the resolved revision. One 200 and one 409, both refreshed to the new note and revision. Exactly one additional audit. The fixture then revoked ADMIN in H2. |
| DENIED | 403. The note and six total audits were unchanged. Both payments remained DONE at KRW 9,900 throughout. |

## Risks and rollback

Different order strings can yield distinct imported evidence rows for one payment. No historical records were rewritten. Count payments from the sales ledger. A pre-existing mismatch was seeded independently of settlement detection. This run did not validate real merchant statements, deposits, production MySQL precision or contention, scheduled detection races, sales builds, payment execution, mail delivery or the separate ignore workflow. No listener remained on port 19452 and no generated web bundle remained in the fixture directory.

Roll back the listed WI055 backend and frontend edits as a pair, along with their matching test and documentation changes. Restore the prior WI052 fixture behavior only after preserving its reports. Keep the historical evidence and handoff. Coordinate any reverted source locations with the shared WI043 anchor checker. No database or deployed rollback is needed. WI057 owns the aggregate scope decision.
