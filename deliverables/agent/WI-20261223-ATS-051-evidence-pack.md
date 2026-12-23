# Evidence Pack: WI-20261223-ATS-051

## Summary

On 2026-12-23 from 20:25 to 20:27 KST, se verified four additional ordinary-mode operations (#6–9) from Chrome through Spring to H2. The payment adapter returned a synthetic success. [Summary](../user/WI-20261223-ATS-051-summary.md) · [Handoff](WI-20261223-ATS-051-handoff.md) · [REQ](../user/REQ-20261223-ATS-007.md).

## Scope / DoD Check

- [x] Compare displayed outcomes, exact HTTP statuses, committed rows and audit transitions.
- [x] Exercise wrong confirmation text, duplicate requests, stale approvals and stale executions.
- [x] Isolate the workflow and run the targeted regression tests. No product fault surfaced in this scenario.

## Reference Documents (Tier 0–2)

The se handoff follows `.claude/config/context-injection-rules.json` for local integration verification.

| Tier | Injected context | Use |
|---|---|---|
| 0 | `docs/standards/` core-principles, development-standards, documentation-standards and glossary | Scope, Java tests, traceability and terms |
| 1 | `docs/policies/` security-policy and quality-gates, `docs/architecture/system-design.md` | Synthetic boundaries, regression and dual reports |
| 2 | `docs/index.md` Current Decision Entry, `docs/current-operations.md`, REQ above, December 23 WI043/048/050 summaries and evidence | [Inventory](WI-20261223-ATS-043-evidence-pack.md#L35), [baseline](WI-20261223-ATS-048-evidence-pack.md), [limits](WI-20261223-ATS-050-evidence-pack.md) |
| 2 | `scripts/validation/sales_held_operations.psv` and `scripts/validation/held-browser/` | Stable operation numbering and isolated browser harness |

## Evidence Pointers

Shared Windows workspace on main at `bf35a9a66899a2ac6bb9c134e3c814c7697a4565`. Only the new [Gradle fixture](../../scripts/validation/held-refund/fixture.gradle), [browser journey](../../scripts/validation/held-refund/screens.cjs#L51), [Spring test](../../scripts/validation/held-refund/HeldRefundTest.java#L91) and this report pair belong to the se implementation. The existing harness and application remain unchanged.

The ordinary React bundle used Chrome 159.0.8154.108 on 127.0.0.1:19451, a random loopback Spring port, in-memory H2 in MySQL mode and a fresh browser context. An allowlist checked every browser write against an observed response. NCP mail, SMTP and the billing relay received zero calls. The Toss test double received one cancellation plus metadata calls. The order, payment, user, administrator, plan and agreement were synthetic.

| Operation | Observed UI and HTTP result | JDBC and mock checks |
|---|---|---|
| #6 refund execution | After preview, request and approval, POST refunds/1/execute returned 200. The UI confirmed success. | Single cancellation for 9,900 KRW matched the stored idempotency key, order and synthetic payment. Refund SUCCEEDED. Original payment DONE, subscription ACTIVE, yearly change pending and local agreement ACTIVE. |
| #7 correction request | Two tabs previewed ACTIVE to CANCELLED. POST entitlement-corrections returned 200, then 409 RESOURCE_DUPLICATE. | One REQUESTED row with refund, member, administrator, reason, previous expiry and pending cycle, target expiry and both requested options. Entitlement unchanged. |
| #8 correction approval | POST entitlement-corrections/1/approve returned 200, then 400 INVALID_STATE_TRANSITION. | One APPROVED record and approval audit event with no entitlement change. |
| #9 correction execution | POST entitlement-corrections/1/execute returned 200. Reopening the page displayed SUCCEEDED and MONTHLY / EXPIRED with execution disabled. | SUCCEEDED with execution actor and timestamp. Expiry moved from day +29 to the test date, both pending fields cleared, local agreement CANCELLED with no renewal retry. Synthetic key material remained. |

For #6 and #9 the wrong typed phrase left the DB unchanged. A tab that still displayed APPROVED fetched detail with GET 200, displayed the prior success and disabled execution without another execution POST. These were UI guards. The server rejection cases were #7 and #8. The [13 database checkpoints](../../scripts/validation/held-refund/HeldRefundTest.java#L125) compared complete ordered audit prefixes through eight events, one each of REQUESTED, APPROVED, PROCESSING and SUCCEEDED for each operation family. Setup #4–5 overlaps WI048.

## Commands and outputs

Run from the root with installed frontend dependencies, Chrome, cached Playwright and the offline Gradle cache. Serialize with other held-operation browser runs.

```powershell
node --check scripts/validation/held-refund/screens.cjs
$env:PLAYWRIGHT_MODULE = (Get-Item "$env:LOCALAPPDATA/npm-cache/_npx/*/node_modules/playwright/package.json" | Select-Object -First 1).DirectoryName
$m = [Threading.Mutex]::new($false, 'Local\ATStudioHeldBrowser')
$null = $m.WaitOne()
try {
    .\gradlew.bat --offline --max-workers=1 --console=plain -I scripts/validation/held-refund/fixture.gradle test
} finally {
    $m.ReleaseMutex()
    $m.Dispose()
}
```

## Tests

Node syntax passed. Gradle succeeded on the first run in 1m 39s. Local log `build/wi051/trial1.log` lines 43–72, SHA-256 `43DC8A3B813F1F7A3088DFEEA9BEE8B47BB15E4D7CE5FE89D84C16B320E58385`. JUnit XML under `build/wi051/test-results/test` reported 47 passed with zero failures, errors or skips.

| Suite | Passed | Seconds |
|---|---:|---:|
| HeldRefundTest | 1 | 58.369 |
| AdminPaymentRefundServiceTest | 13 | 0.383 |
| AdminPaymentEntitlementCorrectionServiceTest | 18 | 1.070 |
| PaymentRefundResilienceIntegrationTest | 15 | 4.183 |

## Risks / Rollback

The fixture checks one same-administrator, full-refund workflow. Provider behavior, actual funds, key deletion, delivery, MySQL, sales builds and operating policy remain outside this result. No release, schedule or download setting changed. The in-memory test database closes with the test process. No listener on 19451 or temporary web directory remained. To withdraw this implementation, remove only `scripts/validation/held-refund/` and this report pair. Preserve the shared fixture and other WIs.
