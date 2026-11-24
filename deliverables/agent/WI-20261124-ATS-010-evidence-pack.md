# WI-20261124-ATS-010 evidence pack

Local SE verification on 2026-11-24 under REQ-20261124-ATS-004. The password signup UI and persistence now bind accepted consent to the exact published text.

## Scope and materials

- [Handoff](WI-20261124-ATS-010-handoff.md) identifies Tier 0 core principles, documentation standards, development standards and glossary, Tier 1 security and quality gates, and Tier 2 WI006–008.
- `src/main/java/com/atstudio/atstudio/config/ConsentPolicyProperties.java` creates the immutable snapshot at startup. Enable with `APP_CONSENT_POLICY_BIND_AT_SIGNUP=true`. Supply Spring YAML keys `app.consent.policy.{terms-of-service,privacy-collection-and-use,marketing}-{version,text}` using the approved plaintext artifacts. All three texts must contain nonblank content. Version labels accept 1–35 ASCII alphanumerics, periods, dashes or underscores. Archive the exact texts and labels per release to retrieve historic originals.
- `service/UtilService.java` and `dto/util/PublicCapabilitiesResponse.java` expose the snapshot through the existing public capabilities response outside listening mode. `frontend/src/pages/auth/SignupPage.tsx` renders each text as plain text and binds each checkbox to the corresponding version.
- `service/UserService.java`, `dto/user/RegisterRequest.java`, and `common/exception/BUSINESS_ERROR.java` under the Java application package match the mandatory terms/privacy and optional marketing versions in the signup transaction. The key is a release label plus SHA-256 of the exact UTF-8 text. The same key is returned to the UI and persisted. Mismatch rejects the signup with HTTP 409. Existing registrations in unbound mode retain their prior policy version behavior. Bootstrap/test fixtures and separate social-profile completion are outside the password signup contract.

## Verification

- Focused Gradle selection: `ListeningSecurityTest` (29), `UserServiceTest` (74), `UtilServiceTest` (15), and `SignupPolicyBindingIntegrationTest` (1). All 119 passed. Isolated build directory configured by the local init script; run `gradlew.bat --offline -I build/WI-20261124-ATS-010/isolated.gradle test` with a separate `--tests "*ClassName"` for each listed class. The initial test runner failed to execute test classes. The focused rerun completed and wrote the per-suite XML under `build/WI-20261124-ATS-010/gradle/test-results/test/`.
- Integration test uses H2 and mocked mail. Required-version omission, stale required version, and stale optional opt-in roll back. Valid required-only and opt-in registrations store exactly the returned versions. The listening capabilities unit check prevents policy text exposure in the B1 response.
- Frontend fixtures exercise display of each text, required controls and the actual registration payload. From `frontend`, `npm test -- src/pages/auth/SignupPage.test.tsx src/api/authError.test.ts` passed 13 tests. Typecheck and ESLint on the changed TypeScript passed.

## Recovery and limits

Restore the previous matched frontend/backend release for application rollback and keep historical consent rows and archived policy originals intact. WI011 integrates this work with the local candidate gate and journey. Production deployment, client-approved original texts, provider mail delivery, actual customers, legal review and live charges are outside this local evidence.
