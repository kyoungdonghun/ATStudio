# Evidence Pack · WI-20261222-ATS-022

## Summary

On 2026-12-22 KST, se tested the B2 account mail changes on a separate Windows worktree based on 207627434fa350a8908f9d4eb02d1115a9ce9496.

## Scope / DoD Check

- [x] Isolate WI021 behavior from pending sales code. Omit sales registration rollback, account filtering and reset rules.
- [x] Check the four affected suites against the existing Gradle build.

## Reference Documents (Tier 0-2)

The [handoff](WI-20261222-ATS-022-handoff.md) supplied the se backend context under .claude/config/context-injection-rules.json.

- Tier 0 covers docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md.
- Tier 1 covers docs/policies/{security-policy,quality-gates}.md.
- Tier 2 covers docs/index.md, REQ-20261222-ATS-008 and WI-20261222-ATS-021-evidence-pack.md.

## Evidence Pointers

- [EmailService](../../src/main/java/com/atstudio/atstudio/service/EmailService.java#L67) preserves previous verification and reset links when B2 relay acceptance is uncertain.
- [EmailVerificationToken](../../src/main/java/com/atstudio/atstudio/entity/EmailVerificationToken.java) tracks attempts with the existing update timestamp. [Repository](../../src/main/java/com/atstudio/atstudio/repository/EmailVerificationTokenRepository.java) retains the accepted replacement.
- [AuthController](../../src/main/java/com/atstudio/atstudio/controller/AuthController.java#L77) acknowledges the B2 reset request without claiming delivery.
- [B2AccountMailIntegrationTest](../../src/test/java/com/atstudio/atstudio/service/B2AccountMailIntegrationTest.java) exercises synthetic relay responses and concurrent retries.

## Commands & Outputs

```powershell
git diff --check -- src
$env:SPRING_CONFIG_LOCATION='classpath:/application.yml'
$env:SPRING_DATASOURCE_URL='jdbc:h2:mem:wi022;MODE=MySQL'
$env:SPRING_DATASOURCE_DRIVER_CLASS_NAME='org.h2.Driver'
$env:APP_BACKGROUND_TASKS_ENABLED='false'
$env:APP_BOOTSTRAP_TEST_USERS_ENABLED='false'
$env:APP_AUDIO_WORKER_ENABLED='false'
.\gradlew.bat --offline --console=plain test --tests '*B2AccountMailIntegrationTest' --tests '*EmailServiceTest' --tests '*VerificationRecoveryIntegrationTest' --tests '*PasswordResetConsumptionIntegrationTest'
```

Whitespace check passed with line ending notices.

## Tests

H2 and mocked relay. Gradle XML results under build/test-results/test showed 12 B2AccountMailIntegrationTest, 18 EmailServiceTest, 1 VerificationRecoveryIntegrationTest and 3 PasswordResetConsumptionIntegrationTest cases. All 34 passed with no skips. The four additional reset cases in the source worktree were outside the selected change. Gradle completed in 76 seconds.

## Risks / Rollback

MySQL concurrency, live delivery, timing and deployment remain unverified. No external service or operational change. Omit the five Java changes above together to withdraw this work. No dependent WI.
