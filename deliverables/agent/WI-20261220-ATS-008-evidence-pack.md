---
version: 1.0
last_updated: 2026-12-20
project: PRJ-ATS-001
owner: cr
category: evidence-pack
status: stable
related_wi: WI-20261220-ATS-008
---

# Evidence Pack · WI-20261220-ATS-008

## Summary

Independent local review on Windows, 2026-12-20 KST, main 2076274 plus existing worktree changes. Corrected synthetic announcement data rejected by MySQL and added controller, payment rollback and outbox tests. The review found no reason to change production service code in this scope.

## Scope / DoD Check

- [x] Reproduce the candidate order tests against the actual MySQL baseline and sales DDL, using fresh loopback data.
- [x] Compare consent, payment, repeated confirmation, recovery, current membership and the pending receipt for a single order.
- [x] Exercise transaction rollback after the receipt insert and prove that a valid retry can be claimed alongside the existing stale-notice tests.
- [x] Leave operating services, backups, B2 controls, repository history, provider accounts and external mail untouched.

## Reference Documents

The [handoff](WI-20261220-ATS-008-handoff.md) and [approved review](../user/REQ-20261220-ATS-003.md) define the cr role and permitted effects under `.claude/config/context-injection-rules.json`.

| Tier | Injected references | Purpose |
| --- | --- | --- |
| 0 | `docs/standards/` core-principles, development-standards, documentation-standards, glossary, evidence-pack-standard | Review and evidence requirements |
| 1 | `docs/policies/` security-policy, quality-gates, access-control-policy | Synthetic identities, access and isolation |
| 2 | `docs/index.md`, `docs/templates/eval-report-template.md`, `docs/design/api-spec.md`, `docs/ui/`, frontend standards and React best practices listed in the handoff | Contract and environment boundaries |
| 2 | [Notice policy](WI-20261220-ATS-003-evidence-pack.md), [executable](WI-20261220-ATS-004-evidence-pack.md), [order fixture](WI-20261220-ATS-005-evidence-pack.md), [UI](WI-20261220-ATS-006-evidence-pack.md), WI-20261219-ATS-030 and 040–045 including the [terms summary](../user/WI-20261219-ATS-043-summary.md) | Prior evidence and policy decisions |

## Evidence Pointers

Paths for the order tests below refer to `src/salesCandidateTest/java/com/atstudio/atstudio/service/SalesOrderEvidenceIntegrationTest.java`.

- Lines 82–104 and 381–390 separate the default embedded fixture reset from the shared setup. Synthetic renewal dates now move the entitlement's valid-from date with the cycle start. The renewal fixture still shifts selected rows, so it does not demonstrate scheduler timing.
- Lines 256–272 and 501–525 create a synthetic administrator for price announcements. The original H2 data used actor ID 1 even when that user no longer existed. The actual `fk_price_change_actor` in `src/main/resources/schema.sql` rejected the insert. Two withdrawal cases failed there. A third case failed its cancellation expectation because the confirmation probe threw before cancellation. No schema constraints were removed.
- Lines 731–805 exercise standalone MockMvc with the real PaymentController, PurchaseConsentController, UserSubscriptionController and PaymentRecoveryReadService. A new annual subscription request returns 201. The returned order and quote pass through five confirmations, renewal consent, confirmation twice, outcome, billing agreement and current subscription. The test checks one provider charge, one payment, one claimable notice, the member ID and next date. The earlier setup order never receives consent.
- `src/test/java/com/atstudio/atstudio/service/BillingAgreementCommandIntegrationTestSupport.java` lines 184–213 and 271 add a resettable, test-only preparation hook. Only the JSON test selects the pure TossBillingProvider.prepareAgreement descriptor with synthetic values and local return paths. All billing authorization and charge outcomes remain test doubles.
- Order tests at lines 822–861 throw after observing the new receipt and period inside the transaction. PaymentOrder remains PROVIDER_SUCCEEDED, while the local payment, subscription, periods, entitlement and notice roll back. Replaying confirmation twice posts those effects once without another charge. A separate first decline can claim its scheduled retry exactly once. The existing cancellation, stop, successful recovery and D−3 cases still suppress or deduplicate messages as expected.
- `scripts/validation/sales_order_mysql.py` and `scripts/validation/sales-order-mysql/SalesOrderMySqlIntegrationTest.java` use the existing private MySQL helper. A generated schema, loopback-only user with data privileges and fresh working directory isolate each run. The adapter checks the actual schema and data directory before returning the test datasource. It inherits the order suite and clears rows only in its disposable schema. The adapter is outside normal Gradle source sets. The runner checks JUnit totals, failures, skips and mandatory cases and verifies temporary directory removal.

## Commands & Outputs

Run from the repository root with the local Gradle cache, Java 17 and Windows MySQL 8 tools. The first command creates its own isolated build and project cache. The second command group reproduces the focused H2 and unit regression run.

```powershell
python -B scripts/validation/sales_order_mysql.py
$d = Join-Path $env:TEMP ("ATS-wi008-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $d | Out-Null
"allprojects { layout.buildDirectory = file('$($d.Replace('\','/'))/out') }" | Set-Content -Encoding utf8NoBOM "$d/normal.gradle"
.\gradlew.bat --offline --no-configuration-cache --max-workers=2 -PsalesCandidate=true --project-cache-dir "$d/cache" -I "$d/normal.gradle" test --tests '*SalesOrderEvidenceIntegrationTest' --tests '*BillingMailOutboxIntegrationTest' --tests '*SalesBillingNoticeTest' --tests '*PaymentRefundResilienceIntegrationTest' --tests '*RecurringRenewalCommandIntegrationTest' --console=plain
```

## Tests

1. First temporary MySQL comparison, 38 of 41 passed. After the fixture repair all three affected cases passed a targeted rerun. The intermediate comparison with three new tests passed 44 of 44. Those results overlap with the final run.
2. The final reusable harness reported `PASS synthetic MySQL 8.0.45 sales order tests 44` and `PASS disposable workspace removed`. It used the baseline schema and order, license and refund DDL with synthetic records. It did not use the production database or a provider account.
3. The separate Gradle XML at `%TEMP%/ATS-20261220-wi008/out/test-results/test` showed 91 passes across five suites. SalesOrderEvidenceIntegrationTest 44, BillingMailOutboxIntegrationTest 9, SalesBillingNoticeTest 9, PaymentRefundResilienceIntegrationTest 15, RecurringRenewalCommandIntegrationTest 14. No failures, errors or skips. The original command also included a filter for BillingAgreementCommandIntegrationTest that yielded no extra class. The 44 order cases are repeated across engines.
4. The MA separately reported a Vitest replay at 00:32 KST using the MySQL-backed MVC response fields from a temporary diagnostic run. Two synthetic checkout identifiers were supplied in memory. Six confirmations, SDK handoff, simulated return, matching account reads and navigation to management succeeded with one prepare, one consent and one confirm. This is supplemental cross-layer evidence. The reusable database runner does not export or retain payment responses.
5. At 00:37 KST the MA reported 837 passes with zero failures, errors or skips for the selected sales, payment, evidence, mail and related backend regressions using offline Gradle with `-PsalesCandidate=true`. This includes the same 44 order cases. At 00:37:51 KST the MA confirmed the UI response replay again after the frontend changes.

## Risks / Rollback

The standalone controller test uses a synthetic principal and omits the application filter chain. It does not establish that a packaged release enables checkout. Payment approval and receipt evidence callbacks are simulated, and the outbox claim does not establish SMTP acceptance or inbox receipt. No live scheduler, server, backup, external network, Toss TEST/LIVE transaction or SENS dispatch was exercised. Remove only the new MySQL harness and adapter and reverse this WI's test changes and preparation hook to roll back. No deployment, migration or data rollback is needed.
