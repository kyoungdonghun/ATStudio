# Evidence Pack · WI-20261223-ATS-012

## Summary

2026-12-23 KST · cr · Windows local source and synthetic React tests. Reviewed WI-007 against the 37 holds, removed the unavailable upload link from integrated sales and identified completed channel statuses as internal records in sales modes.

[Handoff](WI-20261223-ATS-012-handoff.md) · [Summary](../user/WI-20261223-ATS-012-summary.md)

## Scope / DoD check

- [x] Compare all 37 decisions, mode and role distinctions, admin navigation and public plan claims.
- [x] Preserve ordinary, B2, listening, historical status, existing edit and removal handling. Leave pricing controls, checkout, PC, signup, API and manifest sources unchanged.
- [x] Reproduce the two issues in synthetic views and retest.

## Reference documents

Handoff context under `.claude/config/context-injection-rules.json`, cr, independent React review, required tiers [0, 1].

- Tier 0 · `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md`.
- Tier 1 · `docs/policies/{security-policy,quality-gates}.md`, `docs/architecture/system-design.md`.
- Tier 2 · `docs/index.md#current-decision-entry`, `.agents/skills/react-best-practices/AGENTS.md`, `docs/standards/frontend-standards.md`, [REQ-001](../user/REQ-20261223-ATS-001.md), [REQ-031](../user/REQ-20261220-ATS-031.md), [trial summary](../user/WI-20261220-ATS-121-summary.md), [WI-001](WI-20261223-ATS-001-evidence-pack.md), [WI-007](WI-20261223-ATS-007-evidence-pack.md).

## Evidence pointers

- Repeated [WI-001 inventory reproduction](WI-20261223-ATS-001-evidence-pack.md#inventory-reproduction) with `python -B -` at root. The 171 controller pairs, 125 integrated, 129 journey, 132 pricing and 2 separate exclusions leave the same 37 held operations. All controller pointers matched. None are admitted by the pricing relay or the 12-pair PC subset. Role rows total 24 ADMIN, 5 public entry, 4 authenticated self, 2 USER-only, 2 business USER. Checked `src/main/java/com/atstudio/atstudio/config/SecurityConfig.java:60–141`, `frontend/src/router/index.tsx:106–165,235–314`, `api/client.ts:95–145` under frontend/src and the read-only preview rule in `src/salesCandidate/java/com/atstudio/atstudio/config/SalesCandidate.java:166`. Classification describes ordinary eligibility. Role enforcement was not exercised through real accounts.
- [All 37 mapped rows](WI-20261223-ATS-001-evidence-pack.md#all-37-held-operations) remain applicable. Payments and entitlements (16) distinguish renewal from switching, agreement deletion and administrative mutations. Messaging and identity (8) preserve mail preview separately. Account and settings (4) retain protected role and settings reads. Certification (3) retains status. Track (3) retains metadata editing only where allowed. Channels (3) retain old batch reads and existing reprocessing.
- Under `frontend/src`, `pages/public/SubscriptionPlanPage.tsx:325–378,581–601` qualifies limits, separates formal FAQ terms and restricts renewal claims to pricing. `pages/subscriber/SubscriptionPaymentPage.tsx:1065–1092` preserves quoted limits and the PC branch. `salesRelease/pcRouter.tsx:7` omits the admin and whitelist screens.
- Changed `layouts/AdminLayout.tsx:92` so both sales modes hide upload, preserving integrated notices and payment operations. The direct integrated URL still explains the hold in `pages/creator/TrackUploadPage.tsx:365–368`. Read-only deep links still stop before the editor. 58 named selling paths including 21 admin paths remain.
- Changed `config/whitelistCopy.ts:26` so sales REGISTERED and CANCELLED badges identify the recorded result while retaining separate labels. EXPORTED still means CSV creation. A saved badge cannot confirm external registration or removal. Test paths in the file list below cover navigation and member and admin status rendering.

## Commands and test results

From `frontend` in PowerShell with installed dependencies.

~~~powershell
$files = 'src/config/whitelistCopy.ts src/layouts/AdminLayout.tsx src/layouts/AdminLayout.test.tsx src/pages/admin/WhitelistChannelManagePage.render.test.tsx src/pages/subscriber/WhitelistChannelPage.test.tsx'.Split(' ')
.\node_modules\.bin\vitest.cmd run --maxWorkers=3 AdminLayout.test WhitelistChannelManagePage.render.test WhitelistChannelPage.test -t 'historical|registration records|navigation consistent'
.\node_modules\.bin\prettier.cmd --check $files
.\node_modules\.bin\eslint.cmd --max-warnings 0 $files
npm.cmd run typecheck
.\node_modules\.bin\vitest.cmd run --maxWorkers=3 salesCandidate.test AdminLayout WhitelistChannel SubscriptionPlanPage SubscriptionPaymentPage SiteSettingsPage UserManagePage UserSubscriptionManagePage MailCampaignsPage CompanyCertManagePage QuestionManagePage TagManagePage TrackManagePage AlbumManagePage AudioProcessingStatus NoticeDetailPage NoticeListPage ProtectedRoute router/index salesIntegrated
~~~

Before the fix the eight new cases had five failures and three passes. Integrated upload remained visible and four channel views lacked record qualifications. The initial formatting check flagged a line break in AdminLayout. After correcting it, Prettier and ESLint passed on the five changed files with zero lint warnings and TypeScript passed.
The final focused run passed all 504 tests across 27 files including the eight added cases.

## Risks and rollback

No built bundle, browser session, live role, provider, real record, external registration, release hash, deployment, subscription or schedule was exercised or changed. Separate package verification is still needed for a rebuilt artifact. Revert only the two WI-012 source changes and the three added test groups listed above, preserving the WI-007 edits. No server or data rollback applies.
