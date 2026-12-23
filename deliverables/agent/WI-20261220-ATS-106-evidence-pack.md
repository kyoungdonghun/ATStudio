# Evidence Pack · WI-20261220-ATS-106

## Summary

QA integration verified a monthly and a yearly first renewal through the actual local renewal service and Chrome downloads on 2026-12-20 KST. Both passed. The provider and mailbox were loopback doubles. Original roadmap stage 18 stays on hold.

## Scope / DoD Check

- [x] Start each case with a fresh synthetic MySQL fixture and a real local storefront signup, consent, purchase and paid delivery.
- [x] Advance only the synthetic purchase timeline to the exact anniversary, preserving the original download time and UUID. Run a single renewal through the owned JVM.
- [x] Verify the approved renewal, redownload, account isolation, license history and operator lookup in each cycle.

## Reference Documents

[Approved REQ](../user/REQ-20261220-ATS-031.md), [handoff](WI-20261220-ATS-106-handoff.md), [prior pricing checks](WI-20261220-ATS-095-evidence-pack.md) and [earlier service-only limit](WI-20261220-ATS-100-evidence-pack.md). Injected Tier 0 core, development, documentation, glossary and frontend standards. Tier 1 quality, security, access and versioning policies. Tier 2 decision index, evaluation template and React guidance.

## Evidence Pointers

- [Journey process](../../scripts/validation/sales_journey.py#L251) enables the one-shot stdin command only for a pricing success trial. The mock records separate order and idempotency keys and returns distinct provider payment keys. Startup checks bind the JAR identity and loopback listener PID.
- [Calendar and ownership guards](../../scripts/validation/sales_storefront_browser.py#L249) share the initial order date shift with the retry fixture. SQL checks database, launch record, server UUID, buyer, first paid order and same-day delivery. Only the original synthetic timeline changes, including the mock receipt timestamp and initial license dates. Neither a renewal payment nor an approval is inserted by the harness.
- [Database checks](../../scripts/validation/sales_storefront_browser.py#L290) observe one original license period immediately after renewal and two only after delivery. They compare the prior delivery snapshot, ownership, contiguous paid dates, disjoint daily entitlements, next billing date and pending notices.
- [Browser checks](../../scripts/validation/sales_storefront_browser.cjs#L543) compare the pre-renewal UUID and detail URL, two distinct orders, dates, replacement label and SHA-256. [Guard tests](../../scripts/validation/test_sales_storefront_relay.py#L211) cover calendar edges, ownership, missing and duplicate matches.

## Commands & Outputs

Windows, local main `207627434fa350a8908f9d4eb02d1115a9ce9496` plus working files. Use the WI-105 release JAR in `build/sales-journey18-java/libs` with SHA-256 `7c41b43f2f786a243c0c60e7c9e91836c9ddfd1aafd957ca6e8ad86ced55c4a5`. The identifier `ats-local-18-20261220` names a local build within roadmap 14A.

~~~powershell
node --check scripts/validation/sales_storefront_browser.cjs
Push-Location frontend
$env:ATS_SALES_RELEASE_ID='ats-local-18-20261220'
.\node_modules\.bin\vite.cmd build --mode sales-storefront
Pop-Location
$env:PLAYWRIGHT_MODULE=Join-Path $env:LOCALAPPDATA 'npm-cache/_npx/e41f203b7505f1fb/node_modules/playwright-core'
$env:ATS_STOREFRONT_PRICING='18'
python -B -m unittest discover -s scripts/validation -p test_sales_storefront_relay.py
python -B scripts/validation/sales_storefront_browser.py monthly-renew annual-renew
~~~

## Tests

Node syntax and Vite passed. Relay tests passed 32/32 in pricing mode, 32/32 with neither mode variable set and 32/32 with only ATS_STOREFRONT_LEGACY=15. These repeat the same suite.

The preliminary run used the prior 154-file web build and passed both cycles. After WI-107 changes, the fresh bundle had 153 served files. Its aggregate SHA-256 before and after the run was `c67254f4cdbd2f4d2bd8db2e5d1ae72b34e8a04252c6c2f3a18a44d9ff5fc27b` using the WI-095 URL-sorted method. The new run added quota and replacement label checks. Both cases exited successfully. No failed renewal trial occurred. No listener remained on 18083 or 18084.

| Final Chrome case | KRW per order | Aged start | Renewal date | New end | Result |
|---|---:|---|---|---|---|
| monthly-renew | 9,900 | 2026-11-20 | 2026-12-20 | 2027-01-20 | PASS |
| annual-renew | 99,000 | 2025-12-20 | 2026-12-20 | 2027-12-20 | PASS |

Each case observed one key issue, two mock charges and approvals, two DONE payments, two pending payment notices, one subscription and one agreement. Three browser file hashes matched the synthetic WAV. The post-renewal quota was one used and four remaining. A different account saw empty histories and a 404 for the license. The administrator found the original license ID.

## Risks / Rollback

The KST due date must have an exact prior calendar anniversary. March 31 has no monthly February 31 predecessor and February 29 has no previous-year February 29. The preflight refuses these cases before that purchase. Days 1–28 work for either cycle. No clock change was used. A delayed start, expired retry gap, changed price, multiple renewals, automatic scheduler, real provider, external mail, restoration and production remain outside this result. The run predates the separate WI-109 projection update.

Rollback by reverting the WI-106 changes in the four linked validation scripts together and discarding the generated storefront. Preserve unrelated files and earlier evidence. No persistent business data migration was made.

## Follow-ups

WI-108 should reconcile this result with the WI-105 application tests and WI-107 UI changes. Keep changed-price renewal and delayed access separate from this on-time scenario.
