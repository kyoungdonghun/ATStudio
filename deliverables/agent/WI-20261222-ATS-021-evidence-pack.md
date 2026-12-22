# Evidence Pack · WI-20261222-ATS-021

## Summary

On 2026-12-22 KST, se reproduced lost predecessor links in the local B2 branch and verified the repair in isolated JUnit tests. [User summary](../user/WI-20261222-ATS-021-summary.md).

## Scope / DoD Check

- [x] Preserve a usable prior verification or password reset link on an unconfirmed replacement.
- [x] Keep the one-minute verification throttle, the original expiry and one-time consumption.
- [x] Verify first registration, rejected and accepted replacements, concurrent resends and public responses without transport or production access.

## Reference Documents (Tier 0-2)

[Handoff](WI-20261222-ATS-021-handoff.md) under .claude/config/context-injection-rules.json for se, backend tests, required Tier 0.

| Tier | Input pointers | Purpose |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope, service transactions and documentation |
| 1 | docs/policies/{security-policy,quality-gates}.md | Identity protection, synthetic verification |
| 2 | docs/index.md, [REQ](../user/REQ-20261222-ATS-007.md), [WI015](WI-20261222-ATS-015-evidence-pack.md) | Local E6 scope, quota refusal at the relay boundary |
| Task | EmailService.java, VerificationRecoveryIntegrationTest.java, PasswordResetConsumptionIntegrationTest.java | Original link issuance, locks and single-use tests |

## Evidence Pointers

- [EmailService](../../src/main/java/com/atstudio/atstudio/service/EmailService.java#L67) keeps B2's prior verification token under the existing user lock until relay acceptance. Acceptance removes preceding rows. Failure deletes the candidate, advances only the predecessor's update timestamp for throttling and leaves its expiry and usage intact. The initial signup flow with no predecessor still commits an unverified account and the first token on a lost acknowledgement. An unconfirmed B2 password reset rolls back its token transaction.
- [EmailVerificationToken](../../src/main/java/com/atstudio/atstudio/entity/EmailVerificationToken.java) uses the existing updatedAt field. [EmailVerificationTokenRepository](../../src/main/java/com/atstudio/atstudio/repository/EmailVerificationTokenRepository.java) excludes the accepted row from deletion. No schema change.
- [AuthController](../../src/main/java/com/atstudio/atstudio/controller/AuthController.java#L73) acknowledges B2 reset requests with the same HTTP 200 and body for a missing account, acceptance or failure. Verification resend remains HTTP 204 with an empty body.
- [B2AccountMailIntegrationTest](../../src/test/java/com/atstudio/atstudio/service/B2AccountMailIntegrationTest.java) uses real JPA transactions, Java MIME construction and MockMvc. The B2 marker, trial gate, encoder and authenticated relay are mocked. Rejection and duplicate cases simulate the same mail exception boundary. The timeout case wraps a synthetic socket timeout. No network socket is opened by the fixture.

## Commands & Outputs

Windows, local main 207627434fa350a8908f9d4eb02d1115a9ce9496 plus prior uncommitted changes. The pre-fix EmailService SHA-256 was b3bb860f0a35c1086883d4acbc61a416ca9098488c09e43c758038bc1d9cc502. Preserve pre-existing sales behavior when reviewing the diff. Test environment variables were scoped to each shell.

```powershell
$env:SPRING_CONFIG_LOCATION = 'classpath:/application.yml'
$env:SPRING_DATASOURCE_URL = 'jdbc:h2:mem:wi021;MODE=MySQL'
$env:SPRING_DATASOURCE_DRIVER_CLASS_NAME = 'org.h2.Driver'
$env:APP_BACKGROUND_TASKS_ENABLED = 'false'
$env:APP_BOOTSTRAP_TEST_USERS_ENABLED = 'false'
$env:APP_AUDIO_WORKER_ENABLED = 'false'
.\gradlew.bat --offline --console=plain test --tests 'com.atstudio.atstudio.service.B2AccountMailIntegrationTest' --tests 'com.atstudio.atstudio.service.EmailServiceTest' --tests 'com.atstudio.atstudio.service.VerificationRecoveryIntegrationTest' --tests 'com.atstudio.atstudio.service.PasswordResetConsumptionIntegrationTest'
Get-FileHash build/libs/*.jar
```

## Tests

The first single-class run failed 7 of 9. Verification and reset predecessors disappeared in all three failure modes. The reset response claimed dispatch. The initial signup and accepted verification replacement passed. After correction the same 9 passed. The final focused run added concurrent denial, expired predecessor and no prior reset link. Gradle completed in 32 seconds. XML reports in build/test-results/test confirmed three H2 memory contexts.

| Suite | Tests | Passed | Failed | Skipped | Seconds |
|---|---:|---:|---:|---:|---:|
| B2AccountMailIntegrationTest | 12 | 12 | 0 | 0 | 20.425 |
| EmailServiceTest | 18 | 18 | 0 | 0 | 0.697 |
| VerificationRecoveryIntegrationTest | 1 | 1 | 0 | 0 | 1.691 |
| PasswordResetConsumptionIntegrationTest | 7 | 7 | 0 | 0 | 2.643 |
| Total | 38 | 38 | 0 | 0 | |

The tracked Java diff passed whitespace checks with existing line-ending notices. All five build/libs JAR SHA-256 values matched before and after. The retained B2 archive SHA-256 is 1b233fca4af453420cc548984fe6019303b3fe5b425f24493fcc06bfbbb8ca4b.

## Risks / Rollback

No JAR was rebuilt, activated or deployed. These checks do not cover MySQL isolation, public network response timing, SMTP delivery, actual account enrollment, inbox arrival or browser behavior. Matching response status and body do not eliminate timing differences. An unreceived initial link requires a new explicit request after the throttle and any relay hold have been resolved. Never retry an uncertain submission automatically. Preserve all existing link and relay evidence. To withdraw, omit only the WI021 changes from a subsequent separately approved build. The prior local sales changes remain in place. No dependent WI.
