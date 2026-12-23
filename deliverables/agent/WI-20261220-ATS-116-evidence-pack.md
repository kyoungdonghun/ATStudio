# Evidence Pack · WI-20261220-ATS-116

## Summary and scope

2026-12-20 KST, qa-integ. Local roadmap 14D trial of the customer renewal controls on the paired pricing release. Isolated Chrome, MySQL, synthetic users and WAV, mock provider and loopback signup mail. No external services or Git writes.

## Reference documents

[REQ](../user/REQ-20261220-ATS-031.md), [handoff](WI-20261220-ATS-116-handoff.md), WI106 and WI108 journey evidence and WI114 and WI115 implementation evidence. The packet supplies Tier 0 core, development, documentation, glossary and frontend standards, Tier 1 quality, security, access and versioning policies and Tier 2 decision index, evaluation template and React guidance. Role qa-integ per context-injection rules.

## Evidence pointers

- [Browser](../../scripts/validation/sales_storefront_browser.cjs#L549) selects and confirms each operation on the management page, checks DELETE 204 then POST 200, reloads and compares status, cycle and dates. In each state it downloads again, verifies the WAV hash and quota, and opens the same license URL and UUID with one unchanged period. [Another user](../../scripts/validation/sales_storefront_browser.cjs#L653) must receive application-mode 403 for both actions.
- [DB checks](../../scripts/validation/sales_storefront_browser.py#L331) and [milestones](../../scripts/validation/sales_storefront_browser.py#L450) compare untouched original quote, consent, paid period and license evidence against the pre-action snapshot. They check ownership, order, grant, dates, agreement and subscription status, cancellation timestamp, payment and notice counts after each redownload and after account isolation. No SQL status changes in either case.
- Windows main 207627434fa350a8908f9d4eb02d1115a9ce9496 plus working files. WI114 JAR SHA-256 b1e57e90f8c67f1a6c85914225bb9fdc568f00883ea4576d460af416b6b5f369 in build/sales-journey18-java/libs. WI115 index and main hashes matched. WI095 URL-ordered aggregate for 153 served assets eaf06cae34b76825dc8c61102a4ef7b3c66b35afd54b33de0ceae6bbf0bae625. Projection source SHA-256 098072f03065220ada7a955b1f0af415352fab162e3dece354e87394abf8599e.

## Commands and tests

With the paired WI114 and WI115 local builds and isolated fixture prerequisites, from repository root

~~~powershell
node --check scripts/validation/sales_storefront_browser.cjs
$env:PLAYWRIGHT_MODULE=Join-Path $env:LOCALAPPDATA 'npm-cache/_npx/e41f203b7505f1fb/node_modules/playwright-core'
$env:ATS_STOREFRONT_PRICING='18'
python -B -m unittest discover -s scripts/validation -p test_sales_storefront_relay.py
python -B scripts/validation/sales_storefront_browser.py monthly-resume annual-resume
~~~

First monthly attempt failed after resumed download. My initial check expected two notices even after reactivation. [UserSubscriptionService](../../src/main/java/com/atstudio/atstudio/service/UserSubscriptionService.java#L302) publishes a separate change confirmation through [BillingNotices](../../src/main/java/com/atstudio/atstudio/service/BillingNotices.java#L141). Corrected the test to require the original two IDs and event keys plus one CHANGE_CONFIRMED and restarted with fresh data. No application change.

Node syntax passed. Pricing relay tests 33/33 passed. Fresh monthly-resume KRW 9,900 and annual-resume KRW 99,000 passed, exit 0. Each showed one mock approval, one order, four matching downloads, one consumed quota unit and four remaining. Both records moved ACTIVE → CANCELLED → ACTIVE without a new order or due date. PAYMENT_SUCCEEDED and CANCELLATION_REQUESTED remained pending exactly once and CHANGE_CONFIRMED appeared exactly once after resume. Another user received both denials and an empty history, with direct license lookup returning 404. Admin lookup passed. Web aggregate unchanged and both listeners absent after exit.

## Risks, rollback and follow-up

This covers unchanged prices within a paid term. It does not exercise later scheduled charging after resumption, changed prices, concurrent duplicate clicks, actual mail delivery, production or provider behavior. Restore only the new resume case branches and checks in these two previously untracked scripts to their earlier state if required. Preserve other journeys and historical records. Hand off to WI117 and WI120 per REQ dependencies. Stage 18 remains on hold.
