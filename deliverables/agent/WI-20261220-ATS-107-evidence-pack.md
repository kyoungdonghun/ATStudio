# Evidence Pack: WI-20261220-ATS-107

## Summary
2026-12-20, se, main 2076274 plus existing local changes. REQ-20261220-ATS-031 original 14B. Aligned controls with pricing-mode holds without enabling API calls.

## Scope / DoD Check
Local source and synthetic UI checks complete. The 41 H rows in WI-101 are existing route contracts omitted from the sales allowlists. A hold does not establish an absent implementation. No proxy, backend, app-mode mapping, download, signup or age changes. No claim of deployment or full end-to-end coverage.

## Reference Documents (Tier 0-2)
WI-107 handoff INPUT POINTERS. Tier 0 core-principles, development-standards, documentation-standards, glossary and frontend-standards. Tier 1 quality-gates, security-policy, access-control-policy and versioning-policy. Tier 2 docs/index.md, eval-report-template and React best practices. WI-101 inventory lines 86–269 and REQ-031.

## Evidence Pointers
Paths relative to frontend/src/pages. Vite maps storefront builds to sales-integrated. Changed surfaces cover 22 held pairs, including variants already restricted in annual mode.

- admin/PaymentOperationsPage.tsx:751,1532,1842–1932,2052,2229,2598–2608,2719–2743,2877–2901,3000–3026. Ten writes covering incidents, settlements, refunds and entitlement corrections. Kept reads, pending-result lookups and available previews including annual review.
- admin/UserSubscriptionCorrectionModal.tsx:783,1065–1160 covers three adjustment writes. Preview and lookup remain. admin/MailCampaignsPage.tsx:201,265,404 covers two campaign writes. Recipient and campaign reads remain.
- admin/WhitelistChannelManagePage.tsx:309–525 covers export creation and status update. Existing batch lookup remains. admin/SiteSettingsPage.tsx:36,88–105 preserves reload. admin/SubscriptionManagePage.tsx:50 holds price announcements. admin/UserManagePage.tsx:44,296,364 holds role edits. admin/CompanyCertManagePage.tsx:475 holds decisions.
- subscriber/WhitelistChannelPage.tsx:220–230,272,390,520 hides explicit registration requests and removes the post-save invitation. Preserved channel edits including existing requeue semantics, primary selection and B2 internal requests.

Other 19 H rows reviewed against existing gates. router/index.tsx:144–242 and B2 trial boundary, auth/LoginPage:117–124 and EmailVerifyPage:153,177 cover forgot/reset, resend, social, completion, marketing unsubscribe and trial consent (7). subscriber/ProfilePage:109,440 and SubscriptionManagePage:330,1010 separate password, marketing, withdrawal, three subscription writes and billing revocation (7). Company application route and subscriber/CompanyCertStatusPage:220,275 cover two member writes. creator/TrackUploadPage:135,246, admin/TrackManagePage:187,453 and components/track/AudioProcessingStatus:83,176 cover upload, deletion and retry (3). Static review only for these guards.

## Commands & Outputs / Tests
From frontend using local node_modules/.bin tools, no installs.

- vitest run src/pages/admin src/pages/subscriber/WhitelistChannelPage.test.tsx --maxWorkers=3 passed 379/379 in 20 files. jsdom reported unsupported document navigation. New tests in admin/PaymentOperationsPage.test.tsx:529, admin/SiteSettingsPage.test.tsx:38 and subscriber/WhitelistChannelPage.test.tsx:138 cover four cases.
- After refining adjustment modal wording, vitest run src/pages/admin/UserSubscriptionManagePage.test.tsx src/test/salesQuoteJourney.integration.test.tsx --maxWorkers=2 passed 36/36 in two files, overlapping the earlier suite.
- npm run typecheck and eslint on the 12 files above passed. Prettier check passed and the final modal edit was formatted again.

## Risks / Rollback
Component tests use mocks, not real billing, delivery, external registration, provider callbacks or a built browser bundle. UI holds do not authorize server access. Reverse only this WI's control, copy and test edits. Preserve pre-existing changes, especially annual refund and channel work.

## Follow-ups
WI-108 independent review and fresh build verification after the concurrent previous-bundle checks. Stage 18 remains held.
