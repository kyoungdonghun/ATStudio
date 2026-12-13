# Evidence Pack · WI-20261212-ATS-018

## Summary and scope

2026-12-12 KST, qa-fe, Windows local main 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 plus 30 tracked frontend/src differences and five untracked sources. No earlier sales screen loss found. Public disclosures and mode-specific test coverage need separate attention.

- [x] Compare navigation, routes, role gates, actions, styles and intentional differences.
- [x] Record focused checks, failures, limits and rollback. No deployment decision.

## Reference documents

[Handoff](WI-20261212-ATS-018-handoff.md) pointers under .claude/config/context-injection-rules.json for qa-fe. Tier 0 docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md. Tier 1 docs/policies/{security-policy,quality-gates}.md. Tier 2 docs/index.md, docs/ui/atstudio-front-list.md, REQ-20261212-ATS-001 through 003, WI001–017 evidence (especially [003](WI-20261212-ATS-003-evidence-pack.md) and [016](WI-20261212-ATS-016-evidence-pack.md)), [baseline history](../user/WI-20261123-ATS-005-summary.md), frontend/src, src/main. Handoff also references scripts and React guidance. No product edits.

## Evidence pointers and commands

Used git status --short --branch, git rev-parse HEAD, git log -1 --format=%as REV, git rev-parse REV:frontend/src REV:frontend/src/router/index.tsx, git show REV:frontend/src/router/index.tsx, git diff --name-status A B -- frontend/src and git diff -U1 HEAD -- frontend/src/layouts frontend/src/router/index.tsx. Python in memory split before function pilotUser, counted path literals and distinct @/pages imports and resolved each candidate import to .tsx.

| Revision | frontend/src tree prefix | Path objects | Distinct page modules |
| --- | --- | ---: | ---: |
| Sep 8 approved 5328482 and 7eae086 | 08cc66b11973 | 56 | 53 |
| Sep 9 58b1011 and Oct 26 f0c73d4 | e93fd11d3501 | 56 | 53 |
| Dec 4 0d2299e sales | d0bc666a93cb | 59 | 56 |
| Working B2 | unstaged and untracked included | 59 | 56 |

The first two pairs share router blob 2cf893f59d79. The later September pair includes upload processing, WAV validation and authentication changes. No path removed. Added /marketing/unsubscribe, /marketing/preferences and /admin/mail-campaigns. All 56 candidate modules exist. Count includes two errors, an admin layout path without its own page and three checkout paths sharing one page. One index redirect is additional. Consent and restoration are inline states without separate paths.

## Entry points and action matrix

Paths below are relative to frontend/src. config/{appMode,pilotMode}.ts and router/index.tsx:97–239,285–291 select sellingRoutes inside TrialSessionBoundary for b2-test. Listening and pilot predicates are false. This is a build setting independent of backend authorization.

| Actor | Entry and actions | Gate or difference |
| --- | --- | --- |
| Guest | Header home, search, catalog, albums, plans, notices, login to signup/reset, verification and provider callback | LoginPage:115–116,395 gates providers by capability. TrackRow:141–194 exposes guest prompts. |
| Existing session | TrialSessionBoundary:16–35 restores or requests consent before Outlet | TrialConsent:133–147 requires age, terms and collection consent separately from marketing. Cross-tab token replacement returns to tracks. |
| USER | Header questions, likes, playlists, downloads, licenses. ProfilePage:78–79,474–491,554 links history, channels, preferences, subscription and withdrawal | Profile and license routes require authentication. Checkout and preferences require USER. Live key rejected by SubscriptionPaymentPage:405. |
| BUSINESS USER | Profile to company status and application | businessOnly checks both type and role. |
| Service-enabled account | SubscriberRoute checks current subscription for three playlist paths and download history. Track list and detail initiate individual downloads | DownloadHistoryPage:558–637 retains selection and history actions outside pilot. TrackDetailPage:320–345 replaces commercial cards with trial use. |
| ADMIN | Header hides plan tab as in September. Dashboard and questions enter admin layout. AdminLayout:20–35,85–88 keeps all 16 menu items | Includes upload, track, album, tag, user, plan, entitlement, payment, channel CSV, license, question, company, notice, campaign and settings operations. Creator pages inherit ADMIN. Listening-only publication controls are excluded. |

Header.tsx:119–123,192–199,245,377,407–425,530 sends both search forms to /tracks?keyword=…&page=1. TrackListPage:200,371 consumes it. Header.module.css:208–221 switches to the mobile menu at 767px. TrackRow.module.css:224–260,284 suppresses metadata columns and narrows actions. TrackRow.tsx:107 renders mobile taxonomy. PlayerBar:98,989 retains library actions in the compact player. The B2 layout CSS adds notice styling only. No pixel or clipping assertion.

Public disclosures reviewed with rg across frontend/src, index.html and public HTML. SignupPage:457–490 and TrialConsent show terms and collection consent. No dedicated public privacy policy or persistent seller information link identified. Company verification and campaign categories serve different functions. NoticeCreatePage:169–188 supports pinning. NoticeListPage:131–134 links to /notices/:noticeId. NoticeDetailPage:229–256 renders plain text and attachments. ValidationConstants:54 caps body at 1,000. NoticeService:71–72 sorts pinned first and SecurityConfig:88–91 permits anonymous GET for list, detail and attachments. No published content or compliance finding inferred.

git show f0c73d4:frontend/src/router/index.tsx confirms subscriberOnly for /downloads and /playlists and authRequired for /licenses, matching B2. [WI014](WI-20261212-ATS-014-evidence-pack.md) records readable history after synthetic expiry at API level. The UI still checks entitlement before displaying download history.

## Tests and diagnosis

From frontend, ran node node_modules/vitest/vitest.mjs run --no-cache --maxWorkers=2 with VITE_APP_MODE=b2-test and these filters under src, each ending in .tsx.

- layouts/Header.test, layouts/AdminLayout.test, router/TrialSessionBoundary.test, router/SubscriberRoute.test, router/ProtectedRoute.test, pages/admin/WhitelistChannelManagePage.render.test and pages/subscriber/WhitelistChannelPage.test. **124 passed, 15 failed**. The five layout and guard files passed.
- Narrowed to both channel files with --reporter=json in memory. Five admin tests missed the sales export button. Member tests missed sales action labels for DRAFT and REJECTED (two renders and two clicks), reprocessing copy (three edits), removal dialog titles (two) and request button (one overlapping refresh). These failed at text or element lookup before proving the affected interactions.
- Same two files under default environment passed 76/76 including explicit mode stubs. jsdom reported unsupported document navigation. Under b2-test with -t B2, 6 passed and 70 were filtered. Admin test lines 73 onward check CSV scope, cancellation and REGISTERED mutation. Member test lines 138 onward verify DRAFT request with the same channel ID and three internal status labels. See config/whitelistCopy.ts, WhitelistChannelManagePage:222–243,318 and WhitelistChannelPage:244–292,445–446,558–584. No B2 mutation failure demonstrated. The six cases do not cover all 15 sales assertions under translated labels.

### Follow-up for all 15 failures

Replayed **all 76 channel tests under b2-test, 76 passed** with Vitest 4.1.4, 5.48 s. The first 15 failures remain reproducible with the original sales wording. For this separate check, Python created exclusive temporary siblings prefixed WI018temp. for the two channel files above. Ran node node_modules/vitest/vitest.mjs run --no-cache --maxWorkers=2 with those two temporary paths. Changed only the literal UI labels, messages and text patterns. Preserved all fixtures, operations, statuses, arguments, result checks and 71 admin / 63 member expect call sites.

- Admin substitutions used WhitelistChannelManagePage:66–72,222–264,318 for the internal CSV title, button, confirmation, scope, status and ambiguous or definitive error copy. The ALL-scope assertion that other states stay unchanged uses the B2 wording “내부 확인 요청(PENDING) 채널만”. Cancel, filters, recovery request count, explicit batch replay and definitive rejection checks passed.
- Member substitutions used WhitelistChannelPage:445–446,558–584 and config/whitelistCopy.ts for the internal request button, edit explanation, resubmission title and confirmation and removal title. The request, edit, delete, overlapping refresh and duplicate-click checks passed.
- Temporary SHA-256 values were 8e6d8e36c81be5be693b93906440d7dacf9a14efe53685d305e646b96e685ec4 (admin) and fa98fc1f5a017af7469acfedf7fee4348e0d3dee8426e4e0f40ed15e8dd8153c (member). Finally removed only the two created siblings and verified both absent and both originals byte-identical. jsdom again reported unsupported document navigation. Mock interactions do not establish filesystem download or server mutation.

## Risks and rollback

No live accounts, hosting, external sends, payment, browser rendering or real downloads tested here. Recheck published notices and capability settings separately. Permanent test sources retain their existing sales assumptions. Only this pack and [the summary](../user/WI-20261212-ATS-018-summary.md) were added. Rollback removes only those two files. No downstream WI in this handoff.
