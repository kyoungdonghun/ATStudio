# Evidence Pack · WI-20261223-ATS-007

## Summary and scope / DoD

2026-12-23 KST · qa-fe · local Windows worktree · [handoff](WI-20261223-ATS-007-handoff.md) · [summary](../user/WI-20261223-ATS-007-summary.md)

- [x] Distinguish trial availability from plan examples and formal policy. Preserve prices, quotation fields and eligibility.
- [x] Preserve channel reprocessing and removal requests. Clarify CSV and internal review. No new registration operation.
- [x] Guard read-only admin editors and actions while retaining list and detail access. Test role changes, settings reload, deep-link routing and channel histories.

## Reference documents

Injection source `.claude/config/context-injection-rules.json`, qa-fe, React UI and validation, required tiers [0]. Project tag ATS.

- Tier 0 · `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md`.
- Tier 1 · `docs/policies/{security-policy,quality-gates}.md`, `docs/architecture/system-design.md`.
- Tier 2 · `docs/index.md#current-decision-entry`, `.agents/skills/react-best-practices/AGENTS.md`, `docs/standards/frontend-standards.md`, [current scope](../user/REQ-20261223-ATS-001.md), [earlier scope](../user/REQ-20261220-ATS-031.md), [trial](../user/WI-20261220-ATS-121-summary.md), [ranked findings](WI-20261223-ATS-001-evidence-pack.md#ranked-corrections-for-isolated-test-work), [requeue precedent](WI-20261220-ATS-107-evidence-pack.md#L18), `frontend/src/config/appMode.ts`, pages and router.

## Evidence pointers

Under `frontend/src`, the command list below enumerates all changed source and test files.

- `router/index.tsx:166–168,287–314` and `layouts/AdminLayout.tsx:85–99,355–365` gate track, album and notice forms and remove preview write navigation. Existing payment gate retained. Notice list and detail hide edit links. Listening still resolves ordinary editor elements.
- `pages/admin/UserManagePage.tsx:44,296,364`, `SiteSettingsPage.tsx:37,87–106`, `SubscriptionManagePage.tsx:49`, `CompanyCertManagePage.tsx:474–477`, `MailCampaignsPage.tsx:201,264,405`, `WhitelistChannelManagePage.tsx:308–523` apply existing integrated holds to both sales modes. Mail preview uses GET. Subscription correction POST preview is disabled in read-only mode only. Existing integrated correction holds remain.
- `pages/admin/TrackManagePage.tsx:279–285,439–480`, audio retry, question status, tag actions and album controls respect preview restrictions.
- `pages/public/SubscriptionPlanPage.tsx:65,325–348,377,586–600`, `pages/subscriber/SubscriptionPaymentPage.tsx:1065–1091`, company status and `WhitelistChannelPage.tsx:389–398,577–597` separate test actions, policy and internal history. The PC checkout branch retains its dedicated wording.
- `test/salesCandidate.test.tsx` checks route elements. Settings and role tests exercise both sales modes with reads. Channel tests cover EXPORTED, REGISTERED and REVISION_REQUESTED edits and the first two removal flows. Plan test checks example quotas and held requests.

## Commands and outputs

In PowerShell from `frontend`, use the local tools.

~~~powershell
$files = 'src/router/index.tsx src/layouts/AdminLayout.tsx src/test/salesCandidate.test.tsx src/pages/admin/CompanyCertManagePage.tsx src/pages/admin/MailCampaignsPage.tsx src/pages/admin/SiteSettingsPage.tsx src/pages/admin/SiteSettingsPage.test.tsx src/pages/admin/SubscriptionManagePage.tsx src/pages/admin/UserManagePage.tsx src/pages/admin/UserSubscriptionCorrectionModal.tsx src/pages/admin/WhitelistChannelManagePage.tsx src/components/track/AudioProcessingStatus.tsx src/pages/admin/TrackManagePage.tsx src/pages/admin/TrackManagePage.listening.test.tsx src/pages/admin/TagManagePage.listening.test.tsx src/pages/admin/TagManagePage.tsx src/pages/admin/QuestionManagePage.tsx src/pages/creator/AlbumManagePage.tsx src/pages/public/NoticeDetailPage.tsx src/pages/public/NoticeListPage.tsx src/pages/public/SubscriptionPlanPage.tsx src/pages/public/SubscriptionPlanPage.test.tsx src/pages/subscriber/SubscriptionPaymentPage.tsx src/pages/subscriber/CompanyCertStatusPage.tsx src/pages/subscriber/WhitelistChannelPage.tsx src/pages/subscriber/WhitelistChannelPage.test.tsx src/pages/admin/UserManagePage.test.tsx'.Split(' ')
.\node_modules\.bin\eslint.cmd --max-warnings 0 $files
.\node_modules\.bin\prettier.cmd --check $files
npm.cmd run typecheck
.\node_modules\.bin\vitest.cmd run --maxWorkers=4 salesCandidate.test SiteSettingsPage SubscriptionPlanPage SubscriptionPaymentPage WhitelistChannel CompanyCertStatusPage AdminLayout TagManagePage TrackManagePage QuestionManagePage AlbumManagePage NoticeListPage NoticeDetailPage UserManagePage UserSubscriptionManagePage CompanyCertManagePage MailCampaignsPage AudioProcessingStatus SubscriptionManagePage router/index
~~~

ESLint passed with zero warnings and errors across 27 files. Initial formatting check flagged 16 files. Applied Prettier to the touched set and rechecked successfully. TypeScript passed. Initial 577 tests passed. The final run passed 579 of 579 across 28 files after expanding role coverage. jsdom reported unsupported document navigation, so no real navigation is inferred. Discovery had Windows wildcard path misses and an attempted read of the pending summary. Explicit source paths resolved those lookups.

## Risks / rollback

Local synthetic tests and route inspection only. No built pricing or PC package verification, actual navigation, server, provider, data, payment, mailing, registration, scheduling, deployment or commercial release. A future bundle needs separate review and fingerprinting. The client controls supplement existing request restrictions. Revert only this WI's UI and test hunks in the listed files, preserving unrelated edits and the WI-107 channel transitions. No backend rollback.
