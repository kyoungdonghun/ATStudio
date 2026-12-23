# Evidence Pack | WI-20261223-ATS-010

## Summary

Independent cr review on the local Windows PC, 2026-12-23 KST. The sales registration guard requires a 19+ declaration, and the new service guard rejects social sign-in before provider access. The verified offline PC bundle remains in TEST HOLD.

## Scope and DoD

- [x] Review WI006 across the public preview, journey, storefront, PC, B2 and standard account paths.
- [x] Reproduce and close the social registration gap at the service boundary.
- [x] Preserve the earlier bundle and compare executable, web and offline mail identities.
- [x] Verify the new Chrome, local MySQL and delayed SMTP flow and reject use of the historical operator approval.

## Reference documents

The [handoff](WI-20261223-ATS-010-handoff.md) applies the cr review rules for tiers 0 and 1 in `.claude/config/context-injection-rules.json`. The scoped build-check, test and create-wi-evidence-pack skills cover local verification and reporting.

| Tier | Inputs | Purpose |
| --- | --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Approval scope, quality and terminology |
| 1 | docs/policies/{security-policy,quality-gates}.md and docs/architecture/system-design.md | Service and release boundaries |
| 2 | docs/index.md#current-decision-entry, .agents/skills/react-best-practices/AGENTS.md and docs/standards/frontend-standards.md | Historical and UI context |
| 2 | [REQ](../user/REQ-20261223-ATS-001.md), [prior REQ](../user/REQ-20261220-ATS-031.md), [WI121](../user/WI-20261220-ATS-121-summary.md), [WI139](WI-20261220-ATS-139-evidence-pack.md) | Authorized scope, baseline and operation limits |
| 2 | [WI002](WI-20261223-ATS-002-evidence-pack.md), [WI006](WI-20261223-ATS-006-evidence-pack.md), scripts/nhn_mail/trial.py and scripts/validation/sales_pc | Registration review, pinned fixtures and comparisons |

## Evidence pointers

Branch main at `93a907c9adf8717fa0069bf7ed4865b1f6ad8fbf` plus local changes. Paths below use Java prefix `src/<source set>/java/com/atstudio/atstudio/`. Scratch logs and preserved copies use `build/WI-20261223-ATS-010/`.

1. Reviewed main/dto/user/RegisterRequest.java:79–90 and main/service/UserService.java:87–120,504–512. Sales markers require literal true for adultConfirmed before user persistence, consent records or email. B2 still requires ageConfirmed. Standard signup keeps its prior rules. salesRelease/config/SalesJourney.java:99–104 and SalesPcAccess.java:200–208 also check the buyer, declaration and marketing choice. The PC checks the policy versions. The frontend preview has no submission. SignupPage.tsx:153–156,225–228,320,572–587 separates the sales and B2 labels and payloads. journeyEntry.tsx and journey.ts:198–211 carry the checked value. The PC browser asserts the request includes the sales field and excludes the B2 field.
2. Found a service-level gap in main/service/auth/OAuth2Service.java:66–73. Sales ingress already withheld social sign-in, but directly calling this service under the sales marker reached a mocked provider request. The new test first failed in the mock at RestClient.post() in social-before.xml and social-before.log. The service now stops for either rehearsal before provider or repository access. test/service/auth/OAuth2ServiceTest.java:44–60 exercises three providers and both markers. test/service/UserServiceTest.java:88–120 uses the application's Jackson 3 reader for missing, null, false, numeric, string and boolean sales declarations and rejects the sales field alone in B2. The first run also exercised the earlier Jackson 2 test.
3. The original PC JAR in before/build/sales-pc-java/libs matches WI139 SHA-256 `b35f382bb6c80d701e4d940a58000717f529a48ce1a533fae5f401437ddcbdaa`. Preserved all six prior Vite files and the input scripts in before/. The first current-source build changed eight classes for registration and earlier verification handling. The service fix also changed OAuth2Service and its nested classes. All 803 application classes matched local compiler output. The five SQL resources match their inputs. Checked the exact release ID, SalesRelease entry point, TEST HOLD marker, absence of B2 and candidate markers and absence of the synthetic launcher.
4. build.gradle:216–226,235 limits LF conversion of application.yml and exclusion of empty archive folders to the PC build. A second project copied 553 Gradle, Java and resource inputs using Git attributes, normalizing 272 and retaining the protected SQL bytes. The first comparison found identical file content with three extra directories in the working build. Excluding empty directories from processResources alone left stale output folders. Excluding them in bootJar matched both the fresh and pre-existing directory layouts. The initial archive inspection during a write failed on the file lock and was repeated after packaging finished. See archive-history.json, lf-rebuild.log, lf-rebuild-empty.log and package-final.log. The temporary build tree and cache were removed after explicit path checks.
5. Compared the web entry, imports, release marker, form text, payload fields, CSS and callback flow with the prior bundle. A second build from 270 LF inputs in an isolated frontend directory produced six identical files. scripts/validation/sales_pc/edge.py:35–40 retains four served files. Only the HTML and two JS pins changed. The CSS pin is unchanged. The separate storefront chunk stays outside the allowlist. scripts/nhn_mail/trial.py:23–24 updates only the two offline literals. The executable at build/sales-pc-java/libs/ATStudio-0.0.1-SNAPSHOT-sales-release.jar has SHA-256 `2ebbbb2b5ee5db1fe0ff8357c62035d4f5ae44dbf1118ac0c6e7d82e3d1fc98e`. The checked browser.cjs has SHA-256 `c7f59fb4c014a8b6b1d76c17c4242fbe5fd6f367de93203a09da3f1a905db877`. The final copies are in final/.
6. scripts/validation/sales_pc/test_pc_review.py:15–54 and test_pc_operator.py:194–231 check the exact offline JAR, browser and served assets. Only within the isolated tests, the copied archive or fake mail step uses the verified offline pin while the operator entry point is disabled. Independent wrong JAR, altered browser byte and wrong HTML digest checks all refused the fixture. The historical operator check also refused the new package without a test pin override. pc_operator.py and reviewed.sha256 remain unchanged. No private input or live operator invocation occurred.

## Commands and tests

Run in separate PowerShell processes from the repository root. Keep the loopback ports 19125, 19412 and 19413 exclusive and the local WI-20261222-ATS-010 NHN worker distribution intact. Use existing dependencies only.

~~~powershell
$env:ATS_SALES_RELEASE_ID='ats-pc-15-20261220'
$work='build/WI-20261223-ATS-010'
.\gradlew.bat --offline --no-daemon --max-workers=2 --project-cache-dir "$work/project-cache" -PsalesRelease=true --console=plain prepareSalesRelease test --tests '*SalesTestConfirmationTest' --tests '*SalesPcAccessTest' --tests '*SalesPcOrdersTest' --tests '*SalesTestReceiptIntegrationTest' --tests '*SalesReleaseTest' --tests '*RestrictedSalesTest' --tests '*SalesJourneyTest' --tests '*UserServiceTest' --tests '*OAuth2ServiceTest' --tests '*EmailServiceTest' --tests '*AuthControllerTest' --tests '*B2TrialConsentIntegrationTest' --tests '*VerificationRecoveryIntegrationTest'
Push-Location frontend
.\node_modules\.bin\vite.cmd build --mode sales-pc-test
Pop-Location
~~~

~~~powershell
Push-Location frontend
.\node_modules\.bin\vitest.cmd run --maxWorkers=2 src/salesRelease/pcTest.test.tsx src/salesRelease/restrictedTestConfirmation.test.ts src/pages/subscriber/SubscriptionPaymentPage.test.tsx src/pages/auth/SignupPage.test.tsx src/pages/auth/EmailVerifyPage.test.tsx src/pages/auth/LoginPage.test.tsx src/api/client.test.ts src/api/auth.test.ts vite.config.test.ts src/salesRelease/pricingMember.test.tsx src/salesRelease/journey.test.ts src/router/TrialSessionBoundary.test.tsx
Pop-Location
python -B scripts/nhn_mail/trial_test.py -v
python -B -m unittest -v scripts.validation.sales_pc.test_edge scripts.validation.sales_pc.test_pc_mail
$env:PLAYWRIGHT_MODULE=Join-Path $env:LOCALAPPDATA 'npm-cache/_npx/e41f203b7505f1fb/node_modules/playwright-core'
python -I -B scripts/nhn_mail/trial.py
$env:ATS_PC15_LOCAL_SYNTHETIC='1'
python -B -m unittest -v scripts.validation.sales_pc.test_pc_review.PcReviewTest.test_historical_operator_review_refuses_offline_package scripts.validation.sales_pc.test_pc_review.PcReviewTest.test_standalone_pc_jar_readiness_only
python -B -m unittest -v scripts.validation.sales_pc.test_pc_review.PcReviewTest.test_conflicting_ledger_stays_on_hold
python -B -m unittest -v scripts.validation.sales_pc.test_pc_operator.RetainedTrialTest
~~~

- Java initially passed 197 tests, then the new social regression failed as above. The three focused checks passed after correction. The expanded suite passed 241 tests with zero errors, failures or skips. See gradle.log, focus.log, java-final.log and suite-xml/. The last packaging-only change was checked against the same class bytes. Existing deprecation and unchecked warnings remain.
- Vite built 144 modules twice with an existing mixed static and dynamic auth import warning. Vitest passed 468 tests in 12 files. See vite.log, vite-lf.log and vitest.log. The offline mail trial passed 10 unit tests, edge passed 7 and PC mail passed 8. See trial-tests-final.log, edge-tests.log and pc-mail.log.
- The initial delayed-mail rehearsal passed on the intermediate archive with the extra folders. The final one passed on the exact pinned JAR. See nhn-offline.log and nhn-final.log. Each uses its own fresh local database. Chrome exercised one designated synthetic signup, verification, login, ordered checkout and callback replay refusal. The fixture observed one mock issue and one KRW 9,900 mock charge, two offline NHN acceptances, both SMTP replies delayed by at least 13 seconds, a matched receipt and shutdown of the three ports.
- readiness.log records rejection of the historical approval and a separate standalone java -jar startup using only a loopback capabilities GET. The two seed users remained, with zero verification tokens, orders, agreements or notices. An attempted second archive reservation was refused.
- ledger.log records a separate Chrome run that refused all seven controlled ledger changes, including price, owner subscription status, event, policy, order and transaction identities and pending key cleanup. The restored fixture reconciled after each case. retained.log records a third independent run on the final package using a synthetic inbox and explicit simulated acknowledgement. It removed only the new matched, stopped test database, retained the anonymous markers until fixture teardown, rejected reuse and closed all ports. The ledger and retained tests use the local SMTP capture, separate from the NHN bridge rehearsal.
- Early PowerShell searches used unsupported glob patterns. Narrowed the file filters and used explicit UTF-8 for source diffs. The initial computed-path scratch cleanup was rejected before execution. After checking the resolved paths and recording the hashes, literal-path cleanup succeeded. The original and final archives remain preserved.

## Risks and rollback

The declaration establishes neither actual age nor guardian consent. The offline mail bridge and payment provider substitute test responses. No real provider traffic, customer data, mailbox, operational quota, B2 runtime, schedules, real payments, deployment, public registration or Git writes were involved. Any changed input requires another bounded review. Keep the operator on hold. For rollback restore only the scoped source changes, offline pins and matching archived assets together. Preserve historical receipts and any unrelated state. No database migration is needed.
