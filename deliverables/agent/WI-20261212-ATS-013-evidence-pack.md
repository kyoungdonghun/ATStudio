# WI-20261212-ATS-013 · B2 member consent boundary

2026-12-12 KST · qa-fe · local working tree based on 0d2299e. [REQ](../user/REQ-20261212-ATS-002.md) · [handoff](WI-20261212-ATS-013-handoff.md) · [summary](../user/WI-20261212-ATS-013-summary.md).

## Scope and inputs

Tier 0 core principles, development and documentation standards and glossary. Tier 1 security policy and quality gates. Tier 2 docs/index.md, WI010 acceptance matrix, WI004/WI008 reports, React best practices, active frontend, WI011 response and WI012 erasure contracts. The current server must expose trialConsentRequired in B2. Missing status never unlocks a restored session.

- [x] frontend/src/router/{index,TrialSessionBoundary}.tsx, store/authStore.ts, pages/auth/LoginPage.tsx, types/index.ts. Verify a restored identity before mounting protected pages. Ignore persisted consent and use server data. An anonymous visitor remains outside the gate. A session-generation change invalidates late requests. Replacing a different tab's credentials cannot silently approve a request.
- [x] frontend/src/api/{auth,client}.ts and pages/auth/{TrialConsent,TrialWithdrawal}.tsx, pages/subscriber/ProfilePage.tsx. Reuse existing capability texts and labels. Validate full versions, separate marketing and require explicit age. Treat JSON and blob reconsent errors alike. Do not retry consent or withdrawal automatically. Replace the interrupted route with /tracks before reopening access. Handle withdrawal in progress separately from a verified success.
- [x] frontend/src/router/TrialSessionBoundary.test.tsx. Synthetic Axios adapter and memory router only. Initial candidate 11 cases passed. The first type build rejected Array.at in a test on this target. Replaced it with slice and repeated type checking. Added three checks covering credential replacement, rejected withdrawal and blob/closure responses.

## Verification

From frontend, Vitest focused on TrialSessionBoundary, LoginPage, client, ProfilePage and authStore with --maxWorkers=2. All 130 passed including 14 new cases. Initial full run with --maxWorkers=4 passed 1,770 across 133 files. Changed-file Prettier check, ESLint with zero warnings, npm run typecheck and tsc -b passed after correction. VITE_APP_MODE=b2-test vite build --outDir ../build/WI-20261212-ATS-013/b2-final produced 152 files. Index SHA-256 dda4760cec529e879c11009dd6bd204fad781fb49deb2c8f7b0126b8b15015f2. Local logs in build/WI-20261212-ATS-013.

The first full Vitest run at 17:35 KST passed all 1,773 tests across 133 files. jsdom emitted its navigation-to-another-document warning. The result covers component and API adapter behavior, not a physical browser navigation.

### Independent review corrections

- Changed frontend/src/api/client.ts, store/{authStore,pilotSession}.ts and router/TrialSessionBoundary.test.tsx. Bind refresh, replay and failure handling to the initiating credentials and session generation. Reject a stale response after a new tab logs in. Two legitimate simultaneous requests still share one refresh. On partial persistence failure, remove only values written by this operation that still match storage. Successful and pending erasure also clear a matching USER pilot session on this device, preserving unrelated and admin sessions.
- Aligned the signup and review retention notice in config/appMode.ts, pages/auth/{SignupPage,TrialConsent}.tsx and the signup test. The first of withdrawal and closure triggers erasure. Separate retention needs its own basis. A new registration is required for official use.
- Verified the final UI build with type, lint and formatting checks plus the full Vitest run starting 17:54 KST. 133 files and 1,782 tests passed. The jsdom warning above remained. Earlier runs overlap this one. Evidence in build/WI-20261212-ATS-013/verified-suite.log and build-verified.log. B2 output b2-verified contains 152 files, index.html SHA-256 55107e8e7983fcd98d81413cdbf59f005e68a6f155c2c688b337207ad1d86348. See WI014 for actual Chrome navigation.

## Limits and rollback

WI014 and WI015 remain responsible for cross-layer browser/server verification and independent review. This WI did not authorize or exercise deployment, external requests, existing accounts, mail, billing, erasure or backup changes. Revert only these frontend hunks, including the three new components and the test. Other B2 and pilot changes remain intact. Keep the previous accepted bundle together with its corresponding server.
