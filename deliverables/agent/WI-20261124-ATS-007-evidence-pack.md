# WI-20261124-ATS-007 · Verification recovery evidence

Date 2026-11-24 KST. Owner SE. [Approved REQ](../user/REQ-20261124-ATS-003.md) and [handoff](WI-20261124-ATS-007-handoff.md). Local synthetic evidence, no external delivery or deployment.

## Implementation

The public capabilities response in UtilService and the frontend auth contract now recognize the configured NCP transport independently of the SMTP host. The selling security chain allows POST /api/auth/resend-verification; the listening filter remains unchanged. AuthController validates the request and returns an empty 204 for all valid addresses. The address is submitted in JSON. The client limit reuses the existing recovery limit configuration. EmailService locks an eligible account before checking the 60-second issuance window. Consumption looks up the user ID, locks the user and re-reads the token with a write lock. The previous token is replaced only on an eligible explicit issuance. EmailVerifyPage exposes the recovery form on the missing-token and verification-error paths.

## Reproduction and outcomes

Isolated Gradle output under build/WI-20261124-ATS-007/gradle. Generate an init script containing `allprojects { layout.buildDirectory.set(file('build/WI-20261124-ATS-007/gradle')) }`. Run the following locally:

```powershell
.\gradlew.bat --offline --console=plain --max-workers=2 -I build/WI-20261124-ATS-007/isolated.gradle test --tests '*VerificationRecoveryIntegrationTest' --tests '*UtilServiceTest' --tests '*AuthRateLimitFilterTest' --tests '*EmailServiceTest' --tests '*NcpMailTransportTest' --tests '*ListeningSecurityTest' --tests '*AuthControllerTest'
```

JUnit XML reports 93 tests, zero failures, errors or skips. H2 verifies two simultaneous explicit requests, one fake submission, expiry replacement, single use, verified and absent accounts, and no SMTP. MockMvc covers anonymous POST, invalid input and listening-mode refusal. The rate limiter rejects repeated client requests.

Frontend in frontend/: direct Vitest run on EmailVerifyPage, SignupPage, PasswordResetPage and authContracts tests, 19/19 passed. npm run typecheck passed. Targeted ESLint and Prettier passed. No live keys, provider status query, real SMTP, inbox claim or browser rollout. Further operational work includes private deployment inputs, accepted-request reconciliation and recipient verification. Revert only the verification feature changes and its tests/documents if withdrawn; no schema migration or persisted operating changes in this WI.
