# Evidence Pack: WI-20261223-ATS-056

## Summary

On December 23, 2026 KST, RE independently checked public operations 17–19. The password reset API now acknowledges the request without claiming delivery. All 39 selected tests passed after the fix.

## Scope and DoD

- [x] Compare the WI053 browser trace with React, Spring, mock mail submissions and committed H2 records.
- [x] Check eligibility, suppression, validity periods, replacement, unconfirmed submissions, single use and the password change.
- [x] Reproduce the inaccurate response, correct it and verify all three operations in a fresh ordinary browser run.

## Reference documents

[Handoff](WI-20261223-ATS-056-handoff.md) supplies the context for RE testing under `.claude/config/context-injection-rules.json`, required tier 0.

| Tier | Injected references and purpose |
| --- | --- |
| 0 | `docs/standards/` core-principles, development-standards, documentation-standards and glossary for delegation, tests and evidence. |
| 1 | `docs/policies/` security-policy and quality-gates, `docs/architecture/system-design.md` for private data handling and review boundaries. |
| 2 | [Decision entry](../../docs/index.md#current-decision-entry), [operations](../../docs/current-operations.md), [roadmap](../user/REQ-20261220-ATS-031.md), [original review](../user/REQ-20261223-ATS-007.md) and [approved scope](../user/REQ-20261223-ATS-008.md). [WI053 summary](../user/WI-20261223-ATS-053-summary.md), [pack](WI-20261223-ATS-053-evidence-pack.md), `build/wi053/test-results/test`, [inventory](../../scripts/validation/sales_held_operations.psv) and [fixture](../../scripts/validation/held-recovery/) for the initial trace. Frontend standards and React guidance concern the unchanged UI. |

Additional evidence includes the [original UI crosswalk](WI-20261223-ATS-043-evidence-pack.md#L46) and [WI110](WI-20261220-ATS-110-evidence-pack.md) for the deliberate difference in reset issuance outside sales.

## Evidence pointers

Windows, branch `main`, HEAD `bf35a9a66899a2ac6bb9c134e3c814c7697a4565` with concurrent working tree changes. The locally compiled ordinary `AuthController.class` SHA-256 was `EBA8BE5BF9BEC54D5796CEE3728CEF4D2BC282CD6EFDAE6F910F0BFD573E377A`. The browser used a fresh Vite build. WI053 XML still contains its original 19 passing cases and 15 database checkpoints. The two SHA-256 digests matched before and after this work.

### Changed files

- [AuthController](../../src/main/java/com/atstudio/atstudio/controller/AuthController.java#L72) returns the same acknowledgment for all reset requests accepted for processing. The previous non-B2 response claimed a message had been sent even when no account existed. The HTTP status, response fields, stored records and B2 wording are unchanged. Current POST annotations for 17, 18 and 19 are at lines 66, 72 and 81. The adjacent social login annotation moved to line 32.
- [PasswordResetConsumptionIntegrationTest](../../src/test/java/com/atstudio/atstudio/service/PasswordResetConsumptionIntegrationTest.java#L184) checks the message along with status and matching bodies for missing accounts, rollback and commit.
- [Gradle fixture](../../scripts/validation/held-recovery/fixture.gradle) uses `build/wi056` and selects five suites. [HeldRecoveryTest](../../scripts/validation/held-recovery/HeldRecoveryTest.java#L84) captures in-memory links, simulates two lost acknowledgments, checks the displayed lifetime against stored timestamps within one second and inspects committed records outside each HTTP transaction. [Browser](../../scripts/validation/held-recovery/screens.cjs#L50) checks visible outcomes, statuses and response text.
- [Workflow checker](../../scripts/validation/sales_held_workflows.py) maps 38 moved source lines in five files from the immutable WI043 matrix to the WI054–056 working tree. [Counterexamples](../../scripts/validation/test_sales_held_workflows.py) check the original coordinates and detect a new one-line shift in each affected file. The correction table is explicit. There is no source search to infer replacement positions.
- This evidence pack and the [user summary](../user/WI-20261223-ATS-056-summary.md).

### Operation checks

[SecurityConfig](../../src/main/java/com/atstudio/atstudio/config/SecurityConfig.java#L69) allows these public routes in ordinary mode. Password login must be enabled. [PasswordResetPage](../../frontend/src/pages/auth/PasswordResetPage.tsx#L68) also checks the reset capability. [EmailVerifyPage](../../frontend/src/pages/auth/EmailVerifyPage.tsx#L29) presents the resend form in ordinary mode. The browser used the normal [auth API](../../frontend/src/api/auth.ts#L207).

| Operation | React and HTTP result | Committed state and transport |
| --- | --- | --- |
| [17](../../src/main/java/com/atstudio/atstudio/service/EmailService.java#L102) | Five 204 responses with identical conditional guidance. Following the accepted link gave 200 and a verification confirmation. | Missing and verified accounts triggered no submission. An unconfirmed submission replaced the seeded record. Immediate repetition preserved that record without sending. After aging its creation time by two minutes, an accepted request produced one new 24-hour link. Verification consumed it, and login stored a refresh value. |
| [18](../../src/main/java/com/atstudio/atstudio/service/EmailService.java#L143) | From the login link into the reset form. Five 200 responses had byte-identical bodies with the same acknowledgment as the UI. | Missing account produced no row or submission. Four requests for the member, including one unconfirmed submission, each produced a different one-hour link and left one unused row. No SMTP fallback. |
| [19](../../src/main/java/com/atstudio/atstudio/service/EmailService.java#L204) | Expired link returned 401 with generic guidance, replaced link 400 with invalid-link guidance. Mismatch stopped before submission. The current link succeeded once with 200. Reuse gave 400. | Rejections preserved state. Success consumed the record, changed the encoded password and cleared the saved refresh value. Old password login returned 401. New login returned 200, stored a new refresh value and rendered the profile. |

Only the synthetic resend creation time and first reset expiration were moved to exercise the time boundaries. There was no automatic retry. Unconfirmed submission means the transport double captured the request and raised an I/O exception. It provides no evidence of delivery.

Ordinary mode retains the replacement even without a receipt. A previously received link can stop working before the new one reaches the user. [The existing ordinary regression](../../src/test/java/com/atstudio/atstudio/service/PasswordResetConsumptionIntegrationTest.java#L196) and WI110 preserve this behavior for reset. The same suite exercises sales rollback with a mocked mode flag. [B2 tests](../../src/test/java/com/atstudio/atstudio/service/B2AccountMailIntegrationTest.java#L107) use a mocked mode flag and relay to verify prior-link preservation for both reissues. These tests grant no access to the held sales routes.

## Commands and outputs

Use cached Gradle dependencies, local frontend dependencies, Chrome and cached Playwright. The isolated child runs on loopback with temporary storage, disabled background work, downloads paused and inert external transports.

```powershell
node --check scripts/validation/held-recovery/screens.cjs
$env:PLAYWRIGHT_MODULE = (Get-Item "$env:LOCALAPPDATA/npm-cache/_npx/*/node_modules/playwright/package.json" | Select-Object -First 1).DirectoryName
$m = [Threading.Mutex]::new($false, 'Local\ATStudioHeldBrowser')
$null = $m.WaitOne()
try {
    .\gradlew.bat --offline --console=plain --max-workers=1 -I scripts/validation/held-recovery/fixture.gradle test
} finally {
    $m.ReleaseMutex()
    $m.Dispose()
}
```

- Before the controller fix, the same Gradle command with `--tests "*PasswordResetConsumptionIntegrationTest.salesForgotPasswordReturnsTheSameResponseAfterRollbackAndCommit"` failed its sole case at 20:36:41. JSON message mismatch on the absent account. Preserved XML under `build/wi056/before`.
- The first focused rerun stopped at test compilation at 20:39:09. The concurrent settlement update had mismatched constructor and method signatures in `AdminPaymentIncidentServiceTest`. A preflight stopped a queued run before Gradle. WI055 synchronized the call sites. The next invocation retained normal test compilation and ran the full selected set.
- Node syntax and targeted `git diff --check` passed. Git reported a line ending normalization warning on the controller. PowerShell XML inspection found 19 database checkpoints and four accepted and two unconfirmed mock submissions in the browser suite. The output stream scan found no fixture address domains, reset or verification query strings, test password prefixes or bearer values. No fixture web directory or listener on 19453 remained.
- The orchestration review found a stale controller anchor at row 17. With the payment UI edits also present, the original checker stopped earlier at control 4. After reconciling payment controls, API calls, two services and the auth controller, `python -B scripts/validation/sales_held_workflows.py` passed 37 source rows, 36 UI call sites, one standalone API and 37 service markers at 20:43 KST. It also matched the 171 relay entries, 132 pricing entries, 37 holds, two separate exclusions and 12 PC routes. `python -B scripts/validation/test_sales_held_workflows.py -v` passed three test methods covering all ten existing counterexamples and six new ones. These static checks are separate from browser coverage.

## Tests

The final run finished at 20:40:49 KST in 70 seconds. Chrome 159.0.8154.108 observed no blocked browser requests, unhandled page errors or unaccounted writes. JUnit XML is under `build/wi056/test-results/test`.

| Suite | Passed | Failed / errored / skipped | Seconds |
| --- | ---: | ---: | ---: |
| HeldRecoveryTest | 1 | 0 / 0 / 0 | 17.938 |
| EmailServiceTest | 18 | 0 / 0 / 0 | 0.936 |
| VerificationRecoveryIntegrationTest | 1 | 0 / 0 / 0 | 2.073 |
| PasswordResetConsumptionIntegrationTest | 7 | 0 / 0 / 0 | 24.693 |
| B2AccountMailIntegrationTest | 12 | 0 / 0 / 0 | 3.684 |

## Separate sales source-set regression

On December 23, 2026 KST, the integration follow-up compiled shared sources under `-PsalesRelease=true`. The first run started at 20:51:05 and completed at 20:52:23. The three correction classes compiled at 20:51:15–16, after the 20:49:56 change. The version of `AdminPaymentEntitlementCorrectionService` and `SalesPeriodGrant` edited at 20:52:11 requires the separate targeted check below.

The temporary local init script `build/wi056/sales-check.init.gradle` overrides `root.layout.buildDirectory` after evaluation with `build/wi056/sales-tests`. It selects the classes below, filters the test environment to ordinary Windows paths, pins classpath test configuration and rejects tasks beyond compilation, resources, classes and test or outputs outside that directory. The test workers use H2, mocks, in-memory MVC requests, fixture files and offline payment and mail doubles. The two sales-specific payment suites use [offline provider overrides](../../src/salesReleaseTest/java/com/atstudio/atstudio/service/SalesTestConfirmationTest.java#L127) and [mock receipt transport](../../src/salesReleaseTest/java/com/atstudio/atstudio/service/SalesTestReceiptIntegrationTest.java#L62). No JAR or application launch task ran. The test cache contains an extracted JaCoCo agent only.

```powershell
$env:ATS_SALES_RELEASE_ID = 'ats-local-18-20261220'
$m = [Threading.Mutex]::new($false, 'Local\ATStudioHeldBrowser')
$null = $m.WaitOne()
try {
    .\gradlew.bat --offline --console=plain --max-workers=1 -I build/wi056/sales-check.init.gradle -PsalesRelease=true test
} finally {
    $m.ReleaseMutex()
    $m.Dispose()
}
```

All 280 cases across 16 XML reports under `build/wi056/sales-tests/test-results/test` passed with zero skips. SHA-256 and last-write timestamps matched for 10 prior JARs in `build/libs` and `build/sales-*/libs`, and 97 prior sales, WI053 and ordinary WI056 JUnit XML files. The sales-related suites overlap ordinary tests above.

| Area | Selected classes and passed cases |
| --- | --- |
| Held routes, transitions and pricing | SalesHeldRoutesTest 37, SalesHeldTransitionsTest 3, SalesJourneyTest 20 |
| Agreement and receipts | BillingAgreementStateMachineTest 14, BillingAgreementTest 6, BillingAgreementApplicationServiceTest 19, SalesTestConfirmationTest 25, SalesTestReceiptIntegrationTest 18 |
| Refunds, entitlement and settlement | AdminPaymentEntitlementCorrectionServiceTest 30, AdminPaymentIncidentServiceTest 2, AdminPaymentRefundServiceTest 13, AdminPaymentSettlementServiceTest 50, PaymentRefundResilienceIntegrationTest 17 |
| Account support | EmailServiceTest 18, PasswordResetConsumptionIntegrationTest 7, VerificationRecoveryIntegrationTest 1 |

The 37 [route probe](../../src/salesReleaseTest/java/com/atstudio/atstudio/config/SalesHeldRoutesTest.java#L148) case names matched the inventory exactly. Pricing and PC checks kept all 37 closed. Ordinary mapping checks stop before argument binding with mocked controllers. The source-set run adds no browser coverage or packaged release proof. The 37-row source checker and 16 counterexamples passed again after the last service edits.

### Targeted final correction check

At 20:56:01–20:57:01 KST, the same command with `-I build/wi056/sales-final.init.gradle` used a second new output directory, `build/wi056/sales-final`. The final service pair compiled at 20:56:10–11. The SHA-256 prefixes changed from `A48ACA824CF5` to `0F6B10F256D2` for AdminPaymentEntitlementCorrectionService and from `2D4BE05DCC64` to `C1282FAA217D` for SalesPeriodGrant. All 74 cases in the three selected classes passed with zero skips. AdminPaymentEntitlementCorrectionServiceTest accounted for 31, SalesTestConfirmationTest for 25 and SalesTestReceiptIntegrationTest for 18. The three suites overlap the earlier 280 and include one additional correction case. The remaining 13 classes were not repeated. The separate sales candidate license tests belong to WI054.

The comparison covered the same 107 prior JARs and XML files, the 16 earlier sales reports, the three correction source files and the correction test. All 127 hashes and timestamps were unchanged across this targeted run. No application archive was produced. The two temporary init scripts and their outputs are local build files. Reproduction after cleaning requires recreating the isolated directory override, task checks and suite filters described above.

## Risks and rollback

NHN enrollment, provider acceptance, inbox delivery, MySQL, packaged builds and actual sales availability remain unverified. The test checked stored refresh state only. The mail double exercises the existing NCP transport interface. Before offering recovery for sale, confirm provider delivery, replacement behavior on unknown outcomes and the retry guidance in the selected build. No routes, release settings, service logic, data schema or schedules changed.

To withdraw this change, restore the prior message branch and import in the controller, remove the JSON message assertion and import, and reverse only the WI056 changes to the three recovery fixture files. Adjust only the checker coordinates whose source edits were withdrawn and keep counterexamples for the remaining files. Retain the original WI043, WI053 and failed WI056 evidence. WI057 owns the combined review.
