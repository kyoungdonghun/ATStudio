# Evidence Pack WI-20261220-ATS-136

## Summary and DoD

QA-FE, 2026-12-20 KST. Windows main 207627434fa350a8908f9d4eb02d1115a9ce9496 plus concurrent work. [REQ-031](../user/REQ-20261220-ATS-031.md), [handoff](WI-20261220-ATS-136-handoff.md), [summary](../user/WI-20261220-ATS-136-summary.md). Original ⑮ only.

- [x] PC-only TEST mode with actual signup, login, checkout and standard SDK loader. No credentials, activation or external calls.
- [x] Require the same participant, monthly STANDARD purchase for KRW 9,900 and one-use quote on provider return. Preserve ordinary HTTPS policy and B2.
- [x] Exercise the guard and rendered checkout with synthetic responses and a browser factory stand-in.

## Reference documents

MA context per .claude/config/context-injection-rules.json. Tier 0 docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md. Tier 1 docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md. Tier 2 docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md and [WI131](WI-20261220-ATS-131-evidence-pack.md), [WI132](WI-20261220-ATS-132-evidence-pack.md).

## Changes and evidence

- [Vite](../../frontend/vite.config.ts#L125), frontend/.gitignore, [entry HTML](../../frontend/sales-pc-test/index.html), [pcEntry](../../frontend/src/salesRelease/pcEntry.ts), [pcRouter](../../frontend/src/salesRelease/pcRouter.tsx), [PcPages](../../frontend/src/salesRelease/PcPages.tsx). Build-only output `dist-sales-pc-test`, minimal routes, no public directory or SDK alias. [Test](../../frontend/vite.config.test.ts#L20) rejects mixed modes. The built main module contains the standard v2 URL. A separate storefront order-validation chunk is unused in PC mode.
- [pcTest](../../frontend/src/salesRelease/pcTest.ts), [client](../../frontend/src/api/client.ts#L67), [auth](../../frontend/src/api/auth.ts), [storage](../../frontend/src/utils/safeStorage.ts#L14). Require exact loopback 19413, matching app and response marker, release ID, restricted phase, TEST key, owner ID and versioned signup notices. Verify SHA-256 of UTF-8 text and reject rehearsal placeholders. Require the pinned server and reviewed policy source separately. Limit APIs, prevent replay, isolate tab storage. [Signup](../../frontend/src/pages/auth/SignupPage.tsx#L134) fixes synthetic profile and adult-only notice and omits availability queries. [Verification](../../frontend/src/pages/auth/EmailVerifyPage.tsx#L65) requires an explicit click and removes token from visible URL.
- [Guard](../../frontend/src/salesRelease/restrictedTestConfirmation.ts#L22), [payment page](../../frontend/src/pages/subscriber/SubscriptionPaymentPage.tsx#L479) and [SDK launch](../../frontend/src/pages/subscriber/SubscriptionPaymentPage.tsx#L777). Check owner via /users/me, quote, plan, order, consent acknowledgement, SDK, exact callback, stored quote consumption and canonical outcome with same subscription and agreement. Six confirmations remain unchanged and explicitly scoped to TEST. The server must independently enforce the adult identity, order cap, customer binding and no renewal.
- [PC tests](../../frontend/src/salesRelease/pcTest.test.tsx), [shared synthetic fixture](../../frontend/src/salesRelease/restrictedFixture.ts), [guard regressions](../../frontend/src/salesRelease/restrictedTestConfirmation.test.ts). Exercise missing or replayed quote, changed role or owner, mismatched marker, policy drift, malformed scope and one successful return.

## Reproduction and limits

From frontend, run Prettier --check on the above 17 frontend source/config files excluding .gitignore, ESLint on TS and TSX, then `npm run typecheck`. All passed. Initial formatting found a syntax typo and React refresh flagged a mixed router export. Initial TypeScript checks found lost customer-key narrowing and unavailable Node declarations in one test. Corrected each before final verification.

`node_modules/.bin/vitest run --maxWorkers=2 src/salesRelease/pcTest.test.tsx src/salesRelease/restrictedTestConfirmation.test.ts src/salesRelease/pricingMember.test.tsx src/pages/auth/SignupPage.test.tsx src/pages/auth/EmailVerifyPage.test.tsx src/pages/auth/LoginPage.test.tsx src/pages/subscriber/SubscriptionPaymentPage.test.tsx src/api/client.test.ts vite.config.test.ts src/api/auth.test.ts` passed 390 tests across 10 files. A non-matching purchaseReturn.test.ts filter in that invocation added no suite.

Set `ATS_SALES_RELEASE_ID=ats-pc-15-20261220` in the build child only and run `node_modules/.bin/vite build --mode sales-pc-test`. Vite 6.4.3 built 144 modules. Static and dynamic imports of api/auth report a nonblocking chunk warning. SHA-256 index.html `7e457f9af9e61a6e313fa5a739e346177ce1a0bde66d599905f66c0e812a3397`, assets/main-IOUqxtbd.js `4d0e8b6e76e451976ba74a24d59c053ce4e011f0cf0f2598718dc1e618f25282`.

WI138 and WI141 own isolated browser and app evidence. This WI proves no provider, SMTP, hosted callback, real delivery or deployment behavior. To roll back, withhold the dedicated output, revert only these source/test changes and restore the local guard fixture. No DB or public changes. Original ⑱ stays closed.
