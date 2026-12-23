# Evidence Pack WI-20261220-ATS-128

## Summary and scope

Independent CR review on 2026-12-20 KST, Windows local main 207627434fa350a8908f9d4eb02d1115a9ce9496 with existing working changes. [REQ-031](../user/REQ-20261220-ATS-031.md), [handoff](WI-20261220-ATS-128-handoff.md), [summary](../user/WI-20261220-ATS-128-summary.md). Reproduced a lost closure during manual withdrawal review, serialized the relevant writes and retested the service on H2 and disposable MySQL.

- [x] Check ownership, confirmation, receipt handling, duplicates, retained evidence and held actions.
- [x] Reproduce the race, fix the mutation ordering and verify terminal status and ordinary/B2 regression cases.
- [x] Identify the older JAR/web pair and boundaries for projection, retention and follow-up. No replacement JAR built here.

## Reference documents

MA packet for cr review per .claude/config/context-injection-rules.json. Direct inputs [WI117](WI-20261220-ATS-117-evidence-pack.md), [119](WI-20261220-ATS-119-evidence-pack.md), [124](WI-20261220-ATS-124-evidence-pack.md), [125](WI-20261220-ATS-125-evidence-pack.md), [126](WI-20261220-ATS-126-evidence-pack.md), [127](WI-20261220-ATS-127-evidence-pack.md).

| Tier | Injected pointers | Purpose |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md | Scope, JPA and UI evidence |
| 1 | docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md | Isolation and controls |
| 2 | docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md | Decision entry and reporting |

## Evidence pointers and fix

1. [QuestionService](../../src/main/java/com/atstudio/atstudio/service/QuestionService.java#L71) serializes the first submission by user, locks their active deletion requests, compares the exact private request text, and returns a matching ticket before publishing either notice. The service also accepts other privacy inquiries. The verified synthetic buyer and current paid period are profile UI conditions, not a payment entitlement inferred from a ticket. Text changes require a coordinated server and client update.
2. On the previous service, an admin reply read OPEN and prepared IN_PROGRESS. Before its status flush, a separate transaction closed the old ticket and another accepted a new request. The reply then committed IN_PROGRESS over CLOSED. The initial two-test run passed racing first submissions but failed the delayed-answer test with actual [OPEN, IN_PROGRESS] instead of [OPEN]. Local build/wi128/baseline.xml SHA-256 7c026fc5469b911705b33001d2c1fef48a56d5ac9b539afe229610378b92a660.
3. [QuestionRepository](../../src/main/java/com/atstudio/atstudio/repository/QuestionRepository.java#L20) and [mutation lookup](../../src/main/java/com/atstudio/atstudio/service/QuestionService.java#L262) now lock the matching sales row before loading the mutable entity. Applied to replies, status and deletion at lines 115, 215 and 230. Java still checks the literal signature for deletion and late replies. Database collation can select a similarly spelled row for locking. Its ID is fixed and its general business rules remain unchanged. [Question.validateTransition](../../src/main/java/com/atstudio/atstudio/entity/Question.java#L51) already rejects every transition out of CLOSED. New replies after closure also fail before answer persistence. No new schema, endpoint, event or automatic settlement. Terminal tickets retain the ordinary admin deletion policy.
4. [Unit test](../../src/test/java/com/atstudio/atstudio/service/QuestionServiceTest.java#L104) covers the locking deletion path for owner and admin in both active states. [Transaction tests](../../src/salesReleaseTest/java/com/atstudio/atstudio/service/SalesWithdrawalConcurrencyTest.java#L94) race two initial submissions, suspend one reply before its status flush and challenge closed requests with both roles and both active states. Real Spring Data repositories with independent transactions, simulated sales marker and an event collector. A bounded lock timeout in the competing closer is expected. Close and resubmit proceed only after the reply commits. No real outbox or transport.
5. [Profile](../../frontend/src/pages/subscriber/ProfilePage.tsx#L545), [intake](../../frontend/src/pages/subscriber/PricingWithdrawal.tsx#L24), [request client](../../frontend/src/api/client.ts#L140) and [adapter tests](../../frontend/src/salesRelease/pricingMember.test.tsx#L435) bind the request to the session, suppress automatic POST replay, check the private pending signature and verify the owner and ID with a detail GET before linking a receipt. A lost result points to the member's own list. [UserService.withdraw](../../src/main/java/com/atstudio/atstudio/service/UserService.java#L179) rejects sales archives before account or billing mutations. The B2 erasure path remains separate. The pricing manifest permits the inquiry workflow and separate cancellation and reactivation. Direct account deletion and refund execution remain absent.
6. [Browser harness](../../scripts/validation/sales_storefront_browser.cjs#L550) and [SQL assertions](../../scripts/validation/sales_storefront_browser.py#L366) match WI127's earlier monthly evidence. Two sequential submissions returned one receipt, another user was denied, the buyer read the operator response, and 12 purchase-related tables were unchanged. Four notices comprised the original payment event and three inquiry events. No concurrent or annual withdrawal browser claim.

## Test evidence

From the repository root with cached dependencies. The initial incremental test run after moving the temporary test into the release test tree returned success but generated only 157 cases and no XML for the new class. This result was insufficient. A distinct, fresh output directory produced the missing class and three named test cases. No shared build cleanup.

~~~powershell
New-Item -ItemType Directory -Force build/wi128 | Out-Null
Set-Content -Encoding ascii -LiteralPath build/wi128/final.gradle -Value "allprojects { afterEvaluate { layout.buildDirectory.set(layout.projectDirectory.dir('build/wi128/final')) } }"
$env:ATS_SALES_RELEASE_ID='ats-local-18-20261220'
.\gradlew.bat --offline --project-cache-dir build/wi128/project-cache -I build/wi128/final.gradle -PsalesRelease=true --max-workers=2 --console=plain test --tests '*SalesWithdrawalConcurrencyTest' --tests '*QuestionServiceTest' --tests '*QuestionTest' --tests '*UserServiceTest' --tests '*B2TrialErasureGuardTest' --tests '*B2TrialWorkerTest' --tests '*SalesReleaseTest'
Push-Location frontend
.\node_modules\.bin\vitest.cmd run src/salesRelease/pricingMember.test.tsx src/pages/subscriber/ProfilePage.test.tsx src/pages/subscriber/QuestionDetailPage.test.tsx src/router/TrialSessionBoundary.test.tsx src/api/domainApis.test.ts --maxWorkers=2
$paths=@('src/pages/subscriber/PricingWithdrawal.tsx','src/pages/subscriber/ProfilePage.tsx','src/pages/subscriber/QuestionDetailPage.tsx','src/api/questions.ts','src/utils/withdrawalRequest.ts','src/salesRelease/pricingMember.test.tsx','src/pages/subscriber/QuestionDetailPage.test.tsx')
.\node_modules\.bin\eslint.cmd @paths
.\node_modules\.bin\prettier.cmd --check @paths
npm run typecheck
Pop-Location
~~~

- Gradle in 57 s. Summed 14 XML roots in build/wi128/final/test-results/test. 160 passed, zero failures, errors or skips. QuestionService 40, Question entity 10, UserService 79, SalesRelease 10, B2TrialErasureGuard 12, B2TrialWorker 6, concurrency 3. Deprecation and unchecked-operation notes. Targeted tests only, no full coverage claim. Scoped git diff --check passed with line-ending warnings.
- Frontend 139 passed across five files in 16.47 s. ESLint, Prettier and tsc passed. No frontend files changed here.
- Additional local command `python -B -u -m build.wi128.run_mysql`. Scratch adapter build/wi128/run_mysql.py SHA-256 0be2e4a1345dbd694ed729c01a9ba722e20463be7f4b6cc1ead30b23fb372f02. This adapter is local build output. It used [isolated](../../scripts/sales_migration/rehearse.py#L32) and its four DDL inputs on MySQL 8.0.45, a generated read/insert/update-only account and a temporary copy of the same three tests. Replace the embedded test DB with this loopback fixture, disable schema initialization and Hibernate DDL, set the competing session's innodb_lock_wait_timeout to one second in place of H2 LOCK_TIMEOUT, and use an isolated Gradle test output. XML under build/wi128/mysql/test-results/test reports 3/3 in 17.782 s. SQL independently counted three OPEN tickets with three distinct owners, two CLOSED, one answer, zero public tickets. Disposable server exited. These are the same three cases on a second database.

## Artifact and migration limits

- Read-only `ATS_STOREFRONT_PRICING=18` pair check with the WI125 digest matched WI124's four values. JAR 5c1cc4a705970e4fa0a3c789568170f281d9c871958cfeddb4768023eb026d01, 794 compiled classes, 155 served URLs, 132 allowed plus 39 held of 171 routes. Comparing every JAR application class against build/wi128/final/classes/java/main produced exactly two differences, QuestionRepository and QuestionService. This JAR predates the fix. Subsequent work needs its own artifact check.
- Recomputed all five WI119 script hashes and counted 52 base plus 5 order, 4 license and 1 refund tables. [Projection](../../scripts/sales_migration/project.py#L147) requires a frozen closed B2 fixture, matching controls, empty destination and an administrator-only roster. Its 12-table copy list excludes questions, answers and question attachments. [B2TrialRecords](../../src/main/java/com/atstudio/atstudio/service/B2TrialRecords.java#L64) removes trial-owned inquiries during erasure. WI119 used two synthetic SIGNUP owners, one retained admin, six plans and two media files. Its separate storage restore used 62 sales tables, one launch table and four files. No fresh migration or restore in this WI. Do not infer retention of paid-member requests from that projection.

## Risks, rollback and follow-up

WI121 should distinguish this source fix from the earlier packaged pair. Rebuild the coordinated release and rerun the pair and withdrawal browser checks under the assigned owner. Confirm the terminal ticket retention and manual review procedure before real use. The work does not repair historical duplicates. To roll back, hold sales intake and reverse only the WI128 service, repository and two test hunks together. Preserve existing requests, WI125 work, all prior receipts and unrelated changes. No real data, external mail or billing, live backups, deployment, Git writes or step 18.
