# Evidence Pack — WI-20261212-ATS-003

## Summary

On 2026-12-12 KST, qa-fe validated the local B2 presentation variant on main at 0d2299e plus the 17 frontend files in this work item. No remote action or external send occurred.

## Scope and reference documents

| Tier | Input | Purpose |
| --- | --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope, conventions, evidence |
| 1 | docs/policies/{security-policy,quality-gates}.md | Data and review boundaries |
| 2 | docs/index.md, deliverables/user/REQ-20261212-ATS-001.md, deliverables/user/REQ-20261104-ATS-002.md, [handoff](WI-20261212-ATS-003-handoff.md), docs/ui/atstudio-front-list.md, frontend/src, .agents/skills/react-best-practices/AGENTS.md | Frontend audit, build and handoff |

Role qa-fe. Injection guidance from .claude/config/context-injection-rules.json. The 2026-08-16 screen inventory supplies the counting convention. Its total predates the three marketing routes.

## Route comparison

Use git show REV:frontend/src/router/index.tsx for 7eae086 (September 8 product), 58b1011 (September 9) and 0d2299e (December 4). For the current source, split before the listeningRoutes declaration and count path entries, index entries and distinct createLazyPage imports including multiline declarations. Compare the sets of paths and imported modules. Resolve each @/pages import to frontend/src/pages plus .tsx.

| Source | Path entries | Index redirects | Distinct pages |
| --- | ---: | ---: | ---: |
| Both September snapshots | 56 | 1 | 53 |
| B2 / selling | 59 | 1 | 56 |

Zero earlier path or module losses. All 56 page modules resolve. Added /marketing/unsubscribe, /marketing/preferences and /admin/mail-campaigns. Checkout and both callbacks share a screen. The admin parent is a layout. The pilot's own route table still redirects / to /tracks.

| Source directory | Pages | Entry points and conditions |
| --- | ---: | --- |
| public | 10 | Home, track list and detail, two album lists and detail, plans, notices and detail, unsubscribe |
| auth | 6 | Login, signup, verification, reset, provider callback and profile completion. Capabilities control available providers and verification. |
| subscriber | 18 | Three playlist views and downloads use SubscriberRoute. Profile, likes, play history, two license views, subscription management, channel registration and three question views require authentication. Checkout and preferences require USER. Company application and status require BUSINESS. |
| creator | 5 | Track upload/edit and album management/create/edit require ADMIN. |
| admin | 15 | Dashboard, users, plans, user subscriptions, payments, licenses, questions, company verification, tags, track management, channel list, notice create/edit, mail campaigns and settings require ADMIN. |
| error | 2 | Server error and catch-all |

Use git rev-parse REV:frontend/src/pages/public/HomePage.tsx and the adjacent HomePage.module.css. Blobs a8f5016801 and 4219f52354 respectively match across those snapshots and 5328482. Header.tsx changed after September. No original interim report image was compared. A matching component cannot establish pixel identity with different live data or surrounding styles.

## Changes and tests

- frontend/src/config/appMode.ts, layouts/{MainLayout.tsx,MainLayout.module.css,AdminLayout.tsx} gate the rehearsal notices on VITE_APP_MODE=b2-test. Existing selling route guards and API paths stay intact.
- Under frontend/src/pages, public/{HomePage,SubscriptionPlanPage,TrackDetailPage}.tsx remove unrestricted-use or commercial-use claims for this variant. auth/SignupPage.tsx explains reset before form submission. subscriber/{LicenseListPage,LicenseDetailPage}.tsx mark the list, modal and direct detail as trial.
- subscriber/SubscriptionPaymentPage.tsx checks the prepared key before SDK entry for both purposes. The five existing confirmations remain mandatory for SUBSCRIBE, labeled as a preview. subscriber/SubscriptionManagePage.tsx qualifies the upgrade and reactivation dialogs and charge result.
- Local mocked tests in the matching .test.tsx files for SignupPage, TrackDetailPage, LicenseListPage, SubscriptionPaymentPage and SubscriptionManagePage. The first four suites passed 148 tests, then the two targeted management cases passed. Final run from frontend with node node_modules/vitest/vitest.mjs run --maxWorkers=4 --reporter=dot passed 1,751 tests across 132 files. Before adding the final two management cases, 1,749 passed.
- npm.cmd run typecheck passed. First pass flagged a test cleanup returning VitestUtils, fixed with a void callback. Local ESLint with --max-warnings 0 on changed TS/TSX passed. Prettier --check on all changed frontend sources passed after formatting flagged files. git diff --check passed.

## Build receipt

From frontend, set VITE_APP_MODE per row and run node node_modules/vite/bin/vite.js build --outDir ../build/WI-20261212-ATS-003/FOLDER using a new empty destination. For each regular file sorted by relative POSIX path, concatenate lowercase SHA256, two spaces, path and LF. Hash the resulting UTF-8 bytes using SHA256. Local build folders are untracked.

| Mode | Folder | Files | Manifest SHA256 |
| --- | --- | ---: | --- |
| b2-test | b2-final and b2-verified | 150 each | 49a409c09e351cc160a80a1591d61ad2bef7f6d02793ba2d39e9d89349a7c1d2 |
| selling | selling | 150 | 72275554b10d2f3442006f494877934a35270237cd0b975488db7b4c13e1d62c |
| pilot | pilot | 48 | fe94b6b911ed23bd3e2431a59f5eb59b48bd1975cf23a0093bbc65a85ededb4f |

Both B2 builds matched. Only the B2 output contained the trial license phrase. Home, signup and checkout chunks were present in B2 and selling, absent in pilot. WI004 uses b2-final.

## Risks, rollback and handoff

The build flag governs presentation. Pair it only with the dedicated server TEST artifact and verify effective signup policies, role checks, callbacks and guard behavior separately. UI tests mock the SDK and server responses. No external mail, payments, database changes, resets, client handoff or VPS checks were performed by this WI. Reverting the listed edits or retaining the existing pilot bundle and matching server leaves the current deployment untouched. WI004 owns browser evidence and integrated acceptance, WI005 the proxy candidate.
