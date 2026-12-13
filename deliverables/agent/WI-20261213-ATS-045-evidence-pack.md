# WI-20261213-ATS-045 · B2 disclosures, business phone and advertising controls

2026-12-13 KST · qa-fe · Windows main 0d2299e with pre-existing worktree changes. [REQ006](../user/REQ-20261213-ATS-006.md) · [Handoff](WI-20261213-ATS-045-handoff.md) · [Summary](../user/WI-20261213-ATS-045-summary.md)

## Scope and references

- [x] Show accessible B2 links on public pages, registration and renewed acceptance. Keep the full privacy notice separate from the required collection consent.
- [x] Suppress the extra business phone on registration, profile completion and updates in B2. Preserve personal phone, business name, non-trial fields and optional marketing choice.
- [x] Block creation and scheduling of advertising campaigns in B2 while retaining policy notices, prior audit access and non-trial UI.

Tier 0 core principles, development standards, documentation standards and glossary. Tier 1 security, quality and access-control policies. Tier 2 AGENTS, .claude/config/context-injection-rules.json, docs/index.md, docs/ui, docs/design, ADR-20261212-001, React guidance, typecheck, ESLint and Prettier. See the handoff for REQ003–006, WI029/032/033/038/039 and WI041 routes. WI043 owns the static document bodies and business anchor. WI044 owns API enforcement.

## Evidence pointers

Under frontend/src, components/TrialPolicyLinks.tsx and its CSS supply three links. layouts/MainLayout.tsx and CSS keep the footer clear of the player. pages/auth/SignupPage.tsx and TrialConsent.tsx link before acceptance. SignupPage, SocialCompleteProfilePage and pages/subscriber/ProfilePage pass null for trial company phone. pages/admin/MailCampaignsPage.tsx omits the advertising kind, explains why and removes scheduling from previously saved ad drafts. Tests are adjacent to each page including MailCampaignWorkflow.test.tsx.

## Local checks

[Isolated run folder](../../build/WI-20261213-ATS-045/). Use python -I -B -S -X utf8 build/WI-20261213-ATS-045/local.py with each argument group below. The one-time Vite build refuses an existing target. The environment excludes local configuration and reads only the isolated working directory for build configuration.

| Arguments | Result |
|---|---|
| tsc / eslint / prettier | TypeScript noEmit passed. Changed-file lint had zero warnings. The first format check identified three changed files, the second passed after formatting just those files. |
| test | 81 passed in 6 suites. Includes the previous B2 user notice, consent, hidden phone, submitted value, nontrial, ad draft and policy cases. |
| test LicenseListPage.test.tsx SubscriptionManagePage.test.tsx SubscriptionPlanPage.test.tsx SubscriptionPaymentPage.test.tsx TrackDetailPage.test.tsx WhitelistChannelManagePage.render.test.tsx WhitelistChannelPage.test.tsx | 330 passed in 8 suites including the matching admin subscription filename. jsdom emitted one unsupported document navigation diagnostic. |
| build | B2 TEST Vite build under frontend in that folder. 152 files, sorted relative manifest frontend.sha256 digest 1d3bddfcd688872504ca4dc0bb492b9624d1043922940c604b6c969e3f387494. |
| browser | Local Chrome at 1366×768, mobile emulation 390×844 and 320×640. The first hit test ran during smooth scrolling. The corrected instantaneous scroll passed six keyboard links, new-window isolation, actual request body and no horizontal overflow at all three sizes. See browser-02.log. |

## Boundaries and rollback

The browser intercepted all requests and used synthetic account responses and document destinations. Original customer material, external providers, VPS, production, actual phone hardware and actual notices were outside this test. No live services started. Preserve WI029 and withhold WI045 to back out this build. Roll back the B2 UI and backend together before reopening access. WI046 must bind the new asset hash and revised JAR, then require independent review.
