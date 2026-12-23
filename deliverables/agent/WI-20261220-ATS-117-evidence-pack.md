# Evidence Pack WI-20261220-ATS-117

## Summary and scope

Independent cr review, 2026-12-20 KST, Windows local main 207627434fa350a8908f9d4eb02d1115a9ce9496 plus existing worktree changes. [REQ-031](../user/REQ-20261220-ATS-031.md), [handoff](WI-20261220-ATS-117-handoff.md), [summary](../user/WI-20261220-ATS-117-summary.md). Original 14 and 15. Reproduced and fixed a case-insensitive fixture ID comparison, separated checker diagnostics and verified monthly and annual controls on one identified pair.

- [x] Reconcile WI112 pins, actual release classes, routes and served bytes before and after the repair.
- [x] Check auth, duplicate submissions, offer holds, ambiguous write recovery, paid delivery, approval and notice counts.
- [x] Distinguish the 16 and 17 synthetic evidence and outstanding conditions. Original 18 stays on hold.

## Reference documents

MA packet per .claude/config/context-injection-rules.json for cr review. Direct inputs [108](WI-20261220-ATS-108-evidence-pack.md), [112](WI-20261220-ATS-112-evidence-pack.md), [113](WI-20261220-ATS-113-evidence-pack.md), [114](WI-20261220-ATS-114-evidence-pack.md), [115](WI-20261220-ATS-115-evidence-pack.md) and [116](WI-20261220-ATS-116-evidence-pack.md).

| Tier | Packet references |
|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md |
| 1 | docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md |
| 2 | docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md |

## Evidence pointers and changes

1. MA reported the 22:56:24 replay failure `duplicate entries or empty classes`. Python zipfile confirmed 1,082 distinct entries in 1,082 and 794 application classes. The release reference tree was absent. The ordinary build/classes/java/main contained 782 classes after the salesCandidate run. [Gradle](../../build.gradle#L157) selects different output roots for the same task. The observed failure was missing comparison input. No process-level deletion trace was collected. [Checker](../../scripts/validation/sales_pair_check.py#L31) now rejects missing/empty reference classes separately from duplicate JAR entries. Both [new tests](../../scripts/validation/test_sales_pair_check.py#L28) failed on the original diagnostic. Confirmed the new specific refusal against the absent tree before compiling. No fallback to ordinary classes, archive extraction or skipped comparisons.
2. After salesqa finished, ran only release compileJava and the four-pin WI112 command. All matched. Copied the original JAR to build/wi117-baseline/ATStudio-0.0.1-SNAPSHOT-sales-release.jar and verified the original hash before rebuilding.
3. [schema.sql](../../src/main/resources/schema.sql#L534) stores pg_transaction_id on a table with utf8mb4_unicode_ci. [H2 test](../../src/salesReleaseTest/java/com/atstudio/atstudio/config/SalesJourneyTest.java#L171) used VARCHAR_IGNORECASE to model the comparison. Running only paidAccessRequiresConsistentEvidenceThroughTheFinalPaidDay failed at line 173 because the uppercase mock ID qualified. [SalesJourney](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesJourney.java#L338) now collects the matching purchase keys and requires one row with exact Java string equality for cancellation and resumption. A case-only difference now fails both tests. The earlier paid proof, user, status, agreement, catalog and key cleanup checks still apply. MySQL browser tests use the valid ID. Malformed-ID refusal was exercised in H2.
4. [UI tests](../../frontend/src/salesRelease/pricingMember.test.tsx#L358) confirm the busy modal ignores Escape and repeated confirmation, 401 on either write causes no refresh or replay, and a failed GET following either accepted mutation is recoverable through GET only. Existing tests cover altered catalog, outstanding offers and stale or lost results. [PricingRenewal](../../frontend/src/pages/subscriber/PricingRenewal.tsx) rechecks session, storage, owner, period, status and offers. The parent remounts by status or shows the read-only retry after failure. UI code and web bundle were unchanged.
5. [PricingConsentService](../../src/main/java/com/atstudio/atstudio/service/PricingConsentService.java#L75) may return no offers on a cancelled agreement. An empty list alone cannot prove eligibility. [Server](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesJourney.java#L291) also rejects resumption if any price-change row exists, including future or historical entries. A pending change invisible to a cancelled user may still lead to a refused action. Cancellation remains available with a valid changed catalog. This serial fixture does not address concurrent price administration.

## Commands and tests

From the project root with the existing local dependencies. Run the [WI112 pinned comparison](WI-20261220-ATS-112-evidence-pack.md) after compileJava on the original inputs, before applying the Java change. Subsequent commands below target the repaired snapshot.

~~~powershell
python -B -m unittest discover -s scripts/validation -p test_sales_pair_check.py
$env:ATS_SALES_RELEASE_ID='ats-local-18-20261220'
.\gradlew.bat --offline -PsalesRelease=true --max-workers=3 compileJava --console=plain
.\gradlew.bat --offline -PsalesRelease=true --max-workers=3 --console=plain test --tests '*SalesJourneyTest' --tests '*IntegratedRoutesTest' --tests '*RestrictedSalesTest' --tests '*UserSubscriptionServiceTest' --tests '*PricingConsentServiceTest' --tests '*SalesReleaseTest' bootJar
$env:ATS_STOREFRONT_PRICING='18'
python -B scripts/validation/sales_pair_check.py --jar-sha256 c72ee72b710c169a4b563d52d32265befca71af391d496655d76d2a73bac8b93 --web-sha256 eaf06cae34b76825dc8c61102a4ef7b3c66b35afd54b33de0ceae6bbf0bae625 --sql-sha256 a3e48d573c644e85534ac56cab55f37a1828de65f5a18f6e01a1b98c2fb49c11 --manifest-sha256 c7c4e08b1550de854ae2626cd8b886252971ea6be6f68468098c1c45ef0e7f3e
python -B -m unittest discover -s scripts/validation -p test_sales_storefront_relay.py
python -B -m unittest discover -s scripts/validation/synthetic-full-restore -p 'test_sales_watch*.py'
$env:PLAYWRIGHT_MODULE=Join-Path $env:LOCALAPPDATA 'npm-cache/_npx/e41f203b7505f1fb/node_modules/playwright-core'
python -B scripts/validation/sales_storefront_browser.py monthly-resume annual-resume
Push-Location frontend
.\node_modules\.bin\vitest.cmd run src/salesRelease/pricingMember.test.tsx --maxWorkers=1
.\node_modules\.bin\eslint.cmd src/salesRelease/pricingMember.test.tsx
.\node_modules\.bin\prettier.cmd --check src/salesRelease/pricingMember.test.tsx
npm run typecheck
Pop-Location
~~~

| Verification | Observed outcome |
|---|---|
| Python | Pair 6/6, pricing relay 33/33, synthetic Watch 34/34 |
| Gradle and JUnit | Build succeeded. 72/72 across ten TEST-*.xml roots in build/sales-journey18-java/test-results/test. SalesJourney 20, IntegratedRoutes 5, RestrictedSales 16, SalesRelease 10, UserSubscriptionService 21. No separate PricingConsentServiceTest XML. Gradle emitted existing deprecation and unchecked-operation notes during the first compilation. |
| UI | 37/37 Vitest. ESLint silent, Prettier and type checking passed. Axios adapter fixtures only. |
| Browser | Both [Chrome](../../scripts/validation/sales_storefront_browser.cjs#L549) and [SQL](../../scripts/validation/sales_storefront_browser.py#L331) monthly and annual cases passed, exit 0. 18083 and 18084 free at 23:02:47 KST. |

The old JAR hash was b1e57e90f8c67f1a6c85914225bb9fdc568f00883ea4576d460af416b6b5f369. Only SalesJourney.class differed in a zipfile comparison of the union of all class paths. The new pinned command matched before and after Chrome for build/sales-journey18-java/libs/ATStudio-0.0.1-SNAPSHOT-sales-release.jar. All 794 class paths and bytes matched the compiler, 153 web URLs and all five SQL files matched. Pricing inventory stayed at 132 allowed and 39 held out of WI101's 171. The two changes from that historical inventory remain DELETE self and POST self/reactivate. No password recovery, plan change or refund execution admitted.

Each cycle retained one synthetic approval and order, one license UUID and period, one quota use and four remaining. DELETE returned 204 and POST 200. Subscription and agreement returned from CANCELLED to ACTIVE without moving expiry. SQL checked PAYMENT_SUCCEEDED and CANCELLATION_REQUESTED once each and then a single CHANGE_CONFIRMED, all pending. Another account was denied both actions and its direct license lookup returned 404.

## Risks, rollback and follow-up

[WI119](WI-20261220-ATS-119-evidence-pack.md) supersedes the [WI111](WI-20261220-ATS-111-evidence-pack.md) test snapshots. Current restore, restart test and projection script hashes matched WI119. Reviewed the same-instance, frozen-writer drill and replayed Watch only. No new dump, restore, cross-instance authority, durable monitoring or delivery claim. [WI120](WI-20261220-ATS-120-evidence-pack.md) originally used the previous JAR. Subsequent builds and workload results need independent identification.

No production, provider, real mail, payment, backup, schedule change, migration or Git writes. No live proof for changed prices, scheduled billing or multiple concurrent changes. Roll back only the WI117 hunks in the five source and test files linked above, then rebuild and compare the corresponding release. Preserve earlier records and keep the controls on hold if the stricter check is absent. WI121 should separate this snapshot from later builds.
