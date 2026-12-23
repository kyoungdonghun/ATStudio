# Evidence Pack · WI-20261223-ATS-024

## Summary

2026-12-23 KST · qa-integ · Windows, Java 17, local synthetic fixtures. The pricing gate kept all 37 held operations closed across four principal configurations. Each operation is paired with a distinct passing business case.

[Requirement](../user/REQ-20261223-ATS-003.md) · [Handoff](WI-20261223-ATS-024-handoff.md) · [Summary](../user/WI-20261223-ATS-024-summary.md)

## Scope and DoD

- [x] Reconcile the exact inventory with sales router declarations, pricing relay and PC scope.
- [x] Exercise ordinary role handling and pricing holds with synthetic Spring requests, with positive controls.
- [x] Run related service and integration tests, account for failed and skipped attempts and keep the application unchanged.
- Independent E review remains with the next assignee.

## Reference documents

Handoff context under `.claude/config/context-injection-rules.json`, qa-integ, API contracts and cross-layer review, required tiers [0, 1].

| Tier | References |
|---|---|
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` |
| 1 | `docs/policies/{security-policy,quality-gates}.md`, `docs/architecture/system-design.md` |
| 2 | `docs/index.md#current-decision-entry` (November pilot), [REQ-003](../user/REQ-20261223-ATS-003.md), [REQ-031](../user/REQ-20261220-ATS-031.md), [WI-121](../user/WI-20261220-ATS-121-summary.md), [WI-001 table](WI-20261223-ATS-001-evidence-pack.md#all-37-held-operations), [WI-012](WI-20261223-ATS-012-evidence-pack.md), `src/salesRelease/resources/pricing-routes.txt` |
| 2 | React guidance in the handoff applies to frontend work. This WI only reads selling router declarations. |

## Evidence pointers

Local main `7fec0b9010a6520ed86d68837b3e370bb53c867a`, existing unrelated tracked and untracked changes plus concurrent work. Results apply to local sources. No sales archive was built or deployed.

- [Matrix](../../scripts/validation/sales_held_operations.psv) rows 2–17 cover payments and entitlements, 18–25 identity and messaging, 26–29 accounts and settings, 30–32 certification, 33–35 tracks and 36–38 channels. Each row specifies a method and path, ordinary role, controller, permitted control, related screen and distinct JUnit case identified by class and title fragment. Screen references include views where a control is hidden. The standalone billing cancellation lacks a dedicated client action in WI-001.
- [Checker](../../scripts/validation/sales_held_check.py) recomputes 171 API pairs, 125 integrated, 129 journey and 132 pricing. The 39 exclusions consist of the exact 37 plus trial consent and immediate account deletion. It executes the pricing relay's compiled route matcher against all 171 concrete examples, checks the PC edge's 12 route declarations, compares 58 selling paths (21 admin) and verifies 36 references to 22 different paths. This is static router coverage. It does not render any page.
- [Role and release probes](../../src/salesReleaseTest/java/com/atstudio/atstudio/config/SalesHeldRoutesTest.java#L92) use the shared sales source set under the 13r Gradle output directory to avoid conflicts. The actual release policy under test is `ats-local-18-20261220`, loaded by `IntegratedRoutes.loadJourney` with the pinned pricing file. Real Spring Security request rules, MVC mappings on mocked controller instances and the ordinary Spring preauthorization evaluator run against guest, USER, ADMIN and mixed USER+ADMIN. Ordinary admission totals 84 of 148 probes (24 admin × 2, 5 public × 4, 4 authenticated × 3 and 4 USER-only × 1). The ordinary probe emits 204 upon admission and stops before binding or executing business code. Retry of audio processing depends on method-level ADMIN authorization. The two business-only operations rely additionally on the service for member type. Authenticated self routes do not imply a USER-only policy.
- With the identity filter and `RestrictedSales.Policy`, pricing admits none of the 148 probes (32 guest 401s and 116 other 403s). Authorized ordinary principals reach the expected controller mapping before the pricing denial. Separate positive pricing policy controls exercise 28 different GET routes with mocked readiness evidence. The PC application predicate denies all 37 with a positive login control. These are in-process checks with synthetic principals, disabled rate limiting, simulated database readiness and no token issuance or live network.
- [New service tests](../../src/salesReleaseTest/java/com/atstudio/atstudio/service/SalesHeldTransitionsTest.java) cover stale administrator status, one approval, duplicate rejection, one audit and no refund execution, plus unknown, recent and older verification requests with a mocked transport. The approval test uses the sales policy branch and real static admin check. The resend test exercises common service behavior without the packaged sales marker.
- Related JUnit cases include H2 upgrade replay, held outcomes, announced pricing, refund recovery, password reset, opt-out, campaign publication and audio retries. Mockito-based service cases cover plan changes, settlement import and reconciliation, certification application, document replacement and review, channel revision, idempotent removal and export. These exercise business methods independently of the blocked sales requests. The 37 distinct case references are representative examples. They do not establish exhaustive branches, production authorization, live purchases or a full HTTP-to-database flow for every operation.

## Commands and outputs

PowerShell at repository root, process-local variables. Use the reviewed local encoder only. The XML directory is replaced on each Gradle test invocation. Read it immediately after the combined run.

~~~powershell
$env:ATS_SALES_RELEASE_ID = 'ats-local-13r-20261220'
$env:ATS_TEST_FFMPEG_PATH = python -B -c "from scripts.sales_migration.project import FFMPEG; print(FFMPEG)"
if ((Get-FileHash -LiteralPath $env:ATS_TEST_FFMPEG_PATH -Algorithm SHA256).Hash -ne '72a489eccd008c2ec2c0a5856c5c75bc3d8bbfa90166c4566865c246445e6aa3') { throw 'Unexpected encoder' }
$classes = 'AdminPaymentRefundServiceTest AdminPaymentEntitlementCorrectionServiceTest AdminSubscriptionCorrectionServiceTest AdminPaymentSettlementServiceTest AdminPaymentIncidentServiceTest BillingAgreementApplicationServiceTest UserSubscriptionServiceTest CompanyCertificationServiceTest WhitelistChannelServiceTest AdminWhitelistChannelServiceTest UserServiceTest SiteSettingServiceTest TrackServiceTest TrackServiceAudioProcessingTest AuthServiceTest EmailServiceTest AuthControllerTest SalesJourneyTest PaymentRefundResilienceIntegrationTest RecurringRenewalCommandIntegrationTest SubscriptionUpgradeCommandIntegrationTest PasswordResetConsumptionIntegrationTest MailCampaignIntegrationTest SalesHeldRoutesTest SalesHeldTransitionsTest TrackAudioPipelineIntegrationTest'.Split(' ')
$filters = foreach ($class in $classes) { '--tests'; $class }
.\gradlew.bat --offline --max-workers=2 -PsalesRelease=true test @filters --console=plain
if ($LASTEXITCODE) { throw 'Gradle tests failed' }
python -B scripts/validation/sales_held_check.py --junit build/sales-integrated-java/test-results/test
if ($LASTEXITCODE) { throw 'Matrix check failed' }
~~~

## Tests and recovery

- Initial 23 classes passed 495 tests. The separate transitions and audio group passed 12 with one optional encoder test skipped while its environment variable was absent.
- First route run passed 36 of 37. The settlement import fixture sent JSON and received 415 before the ordinary ADMIN probe. The controller consumes multipart form data. Correcting only the test's content type yielded 37 of 37.
- Combined run without explicit encoder passed 544 with one skipped. A concurrent read while adding Korean JUnit titles saw an ASCII decode failure. The checker uses UTF-8 explicitly. It matched all 37 route cases and all 37 distinct business examples. Initial read-only shell searches using brace or wildcard expansion failed and were replaced with explicit paths.
- The scoped `--tests TrackAudioPipelineIntegrationTest.realConfiguredEncoderRunsApplicationPipelineInTemporaryStorage` run passed 10 synthetic combinations with the hash-checked encoder.
- Final combined run with encoder, 26 classes, 554 passed, 0 failed, 0 errors and 0 skipped in 1m09s. The matrix checker passed for all 171 relay examples, 58 selling declarations, 37 named route cases and 37 distinct business examples. Counts use the final run alone. Earlier attempts overlap.

## Risks and rollback

No change to application code, runtime settings, data, release pins or permissions. Preserve all holds. The matrix is tied to current method and path patterns and JUnit display names. Review any renamed title or changed permission before updating it. Rollback removes only the two new test files and two validation files linked above. Supersede this evidence and the linked summary if necessary. No server or provider rollback applies.

## Follow-up

Independent E review should recheck role and scope assumptions and rerun the matrix. Live external delivery, settlement, real business documents, actual channel registration, customer consent, production credentials, commercial opening and original delivery remain outside this WI.
