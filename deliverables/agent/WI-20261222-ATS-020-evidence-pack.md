# Evidence Pack · WI-20261222-ATS-020

## Summary

On 2026-12-22 KST, qa-fe reproduced a short client timeout and 401 replay in three B2 mail requests. Only those requests now wait up to 75 seconds and opt out of automatic auth replay. [User summary](../user/WI-20261222-ATS-020-summary.md)

## Scope / DoD Check

- [x] Trace the synchronous signup, verification resend and password recovery requests.
- [x] Reproduce timeout and replay, limit the change to B2 and preserve existing PC and general behavior.
- [x] Check related pages, authentication contracts, type safety, lint and formatting with synthetic inputs.

## Reference Documents (Tier 0–2)

[Handoff](WI-20261222-ATS-020-handoff.md) under [REQ](../user/REQ-20261222-ATS-007.md). MA supplied the pointers under `.claude/config/context-injection-rules.json`. The qa-fe role requires Tier 0. This review also used the project React, typecheck, ESLint and Prettier skills.

| Tier | Input | Purpose |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Engineering standards and evidence |
| 1 | docs/policies/{security-policy,quality-gates}.md | Synthetic data and regression requirements |
| 2 | docs/index.md, REQ above, [WI015](WI-20261222-ATS-015-evidence-pack.md), .agents/skills/react-best-practices/AGENTS.md, docs/ui/index.md, docs/design/index.md | Candidate timing, UI scope and requests |
| Task | frontend/src/api/{client,auth}.ts, scripts/nhn_mail/VPS.md, src/main/java/com/atstudio/atstudio/service/EmailService.java | Client defaults, exclusions and mail dispatch |

## Evidence Pointers

- [UserService](../../src/main/java/com/atstudio/atstudio/service/UserService.java#L120) and [AuthController](../../src/main/java/com/atstudio/atstudio/controller/AuthController.java#L66) invoke [EmailService](../../src/main/java/com/atstudio/atstudio/service/EmailService.java#L218) synchronously. Consuming an existing link does not send email. Billing and campaign dispatch have separate scheduled paths.
- [auth.ts](../../frontend/src/api/auth.ts#L115) adds a private helper for the three POST paths. It preserves the registration payload and delegates to the unmodified [client](../../frontend/src/api/client.ts#L35). Its existing [401 handler](../../frontend/src/api/client.ts#L392) honors skipAuthReplay. No global or payment timeout changed.
- The 75-second HTTP request limit is an engineering choice. The [mail defaults](../../src/main/resources/application.yml#L36) give 5 seconds for connecting and 10 for writing. With the 45-second candidate read limit this leaves a nominal 15 seconds for application and transport overhead. SMTP may perform multiple reads. These values provide no hard end-to-end guarantee.
- [authMailTimeout.test.ts](../../frontend/src/api/authMailTimeout.test.ts#L35) models elapsed time with an Axios adapter. The real request/response interceptors run with synthetic state. Checks cover one dispatch, a successful mocked refresh if invoked, timeout, 401, unrelated flows, a direct 500 ms limit with skipAuthReplay, ordinary mode and the PC client default.

## Commands & Outputs / Tests

Windows, local main `207627434fa350a8908f9d4eb02d1115a9ce9496` plus existing changes. Run in frontend with installed dependencies.

1. Before the fix, `npm test -- src/api/authMailTimeout.test.ts --reporter=dot` failed seven of nine cases. Three 45-second responses exceeded 15 seconds and three 401 responses entered refresh. One PC fixture lacked the build-time release ID. Supplying a synthetic release ID and mocking successful refresh isolated the replay. `npm test -- src/api/authMailTimeout.test.ts -t '401|PC test' --reporter=dot` passed the PC case and showed two dispatches for each of the three denied requests.
2. After the fix, the focused set passed 9/9. `npm test -- src/api/authMailTimeout.test.ts src/api/authContracts.test.ts src/api/client.test.ts src/pages/auth/SignupPage.test.tsx src/pages/auth/EmailVerifyPage.test.tsx src/pages/auth/PasswordResetPage.test.tsx src/router/TrialSessionBoundary.test.tsx src/test/salesCandidate.test.tsx --maxWorkers=2 --reporter=dot` passed 121/121 in eight files in 11.70 seconds, including those nine.
3. `npm run typecheck` passed. `.\node_modules\.bin\eslint.cmd src/api/auth.ts src/api/authMailTimeout.test.ts --max-warnings 0` returned zero. `.\node_modules\.bin\prettier.cmd --check src/api/auth.ts src/api/authMailTimeout.test.ts` passed both files. `git diff --check -- frontend/src/api/auth.ts` from repository root passed.

## Risks / Rollback

The adapter simulates delay in jsdom. No native browser, real proxy, external mail, charge or deployment was involved. HTTP success cannot confirm provider acceptance or receipt. On uncertainty, preserve the claim and reconcile before a new attempt. To withdraw, remove only postWithMail, its added import and its three call-site changes, plus the new focused test if appropriate. Keep the pre-existing PC and integrated sales changes and prior build artifacts. No dependent WI.
