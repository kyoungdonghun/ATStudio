# Evidence Pack: WI-20261223-ATS-052

## Summary and scope

December 23, 2026 KST · qa-integ · [approved REQ](../user/REQ-20261223-ATS-007.md) · [handoff](WI-20261223-ATS-052-handoff.md) · [user summary](../user/WI-20261223-ATS-052-summary.md)

- [x] Exercise ordinary ADMIN operations 13, 14 and 16 through the payment screen, check HTTP outcomes, committed H2 state and audits.
- [x] Test duplicates, malformed input and a revoked administrator using synthetic records.
- [x] Leave sales restrictions, operational data, schedules and shared fixtures unchanged. No downstream WI.

## Reference documents

Injected context followed `.claude/config/context-injection-rules.json` for qa-integ testing.

| Tier | Inputs | Purpose |
| --- | --- | --- |
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` | Auditability, test evidence and terminology |
| 1 | `docs/policies/{security-policy,quality-gates}.md`, `docs/architecture/system-design.md` | ADMIN role, import privacy, regression and dual outputs |
| 2 | [Decision entry](../../docs/index.md#current-decision-entry), [operating limits](../../docs/current-operations.md), REQ007, WI043/048/050 summaries and evidence, [inventory](../../scripts/validation/sales_held_operations.psv#L14), [WI044 fixture](../../scripts/validation/held-browser) | Confirm the prior 12 ordinary operations and reuse isolated browser mechanics |

## Evidence pointers

- Local `main` at `bf35a9a66899a2ac6bb9c134e3c814c7697a4565`, concurrent unrelated work. The [Gradle fixture](../../scripts/validation/held-settle/fixture.gradle) compiled ordinary sources into `build/wi052`. No release artifact or running service was used.
- [Spring setup](../../scripts/validation/held-settle/SettlementBrowserTest.java#L36) uses a random loopback port, classpath test settings, in-memory H2 and temporary storage. [Seed](../../scripts/validation/held-settle/SettlementBrowserTest.java#L86) supplies two historical KRW 9,900 payments and one pre-existing amount mismatch. [JDBC assertions](../../scripts/validation/held-settle/SettlementBrowserTest.java#L131) run after HTTP transactions. The test also checks mock payment and mail boundaries.
- [Browser actions](../../scripts/validation/held-settle/screens.cjs#L69) use [ordinary React controls](../../frontend/src/pages/admin/PaymentOperationsPage.tsx#L768). [Local Vite preview](../../scripts/validation/held-settle/screens.cjs#L134) proxies API calls to Spring. Only login and the three writes are permitted. The child checks unexpected requests and page errors, closes Chrome and removes its generated bundle.

## Test evidence

With cached local dependencies, installed Chrome, Node, JDK 17 and no competing fixture, run from the repository root in PowerShell.

```powershell
$env:PLAYWRIGHT_MODULE = (Get-Item "$env:LOCALAPPDATA/npm-cache/_npx/*/node_modules/playwright/package.json" | Select-Object -First 1).DirectoryName
node --check scripts/validation/held-settle/screens.cjs
.\gradlew.bat --offline --console=plain --max-workers=1 -I scripts/validation/held-settle/fixture.gradle test
```

During concurrent work each run held the local `Local\ATStudioHeldBrowser` mutex. Node syntax passed. Local logs are under `build/wi052`. The first run (`run-202805.log`) failed 1/50. The incident PUT returned 200 and the initially OPEN-only list removed that row. The test then timed out waiting for a RESOLVED row. The [corrected test](../../scripts/validation/held-settle/screens.cjs#L121) explicitly selects RESOLVED and checks the fresh GET. No application change. Re-execution used a fresh in-memory database.

Final run (`run-202937.log`, 20:29–20:30 KST) passed 50/50 in 46 s with zero skipped. See `build/wi052/test-results/test/TEST-*.xml` for individual tests and UI/DATABASE output. Chrome 159.0.8154.108. No coverage threshold assessed.

| JUnit suite | Passed | Seconds |
| --- | ---: | ---: |
| SettlementBrowserTest | 1 | 39.168 |
| AdminPaymentSettlementServiceTest | 48 | 1.030 |
| AdminPaymentIncidentServiceTest | 1 | 0.354 |

### Seven independent JDBC checkpoints

| Operation | HTTP and UI observation | Persisted result |
| --- | --- | --- |
| 13 CSV | POST 200, partial completion. One valid row and one gross amount with three decimal places | One completed attempt, one MATCHED row and one import audit |
| 13 DUPLICATE | POST 200, second import of only the valid row counted one duplicate | Separate completed attempt, zero new settlements or audits |
| 14 INVALID_RANGE | POST 400, end before start | Still one settlement and audit |
| 14 GAP | POST 200, one skipped, one created | Second payment gets PROVIDER_SETTLEMENT_NOT_FOUND and a reconciliation audit |
| 14 REPEATED | POST 200, two skipped | Still two settlements and audits |
| 16 RESOLVED | PUT 200, filtered GET 200, updated row visible | OPEN to RESOLVED with actor, timestamp, note and one new audit. Fixture then changes the operator role only in H2 |
| 16 DENIED | PUT 403 on the open edit form, error shown | Resolution preserved, total audits still three |

Both payments remained DONE at KRW 9,900 throughout. The second import tests row deduplication across distinct attempts. It does not exercise same-key recovery. The incident was seeded independently of missing settlement detection. No provider detection, correction of funds or genuine settlement was exercised.

## Risks and rollback

H2 results cover this ordinary local path only. MySQL concurrency, production, real CSV feeds, mail, payment and sales-mode behavior are outside this run. No trial policy or application source changed. After completion no listener remained on port 19452 and no generated `web-*` directory remained. Withdraw only the new `scripts/validation/held-settle/` files and this WI report pair to roll back. Preserve prior evidence, the handoff and concurrent work.
