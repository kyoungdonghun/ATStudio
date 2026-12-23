# Evidence Pack: WI-20261219-ATS-017

## Summary

qa-fe reviewed the B2 and regular selling UI at local main `207627434fa350a8908f9d4eb02d1115a9ce9496` on 2026-12-19 KST. The two builds share 59 path declarations. Changing the build mode alone would remove safeguards and leave several customer journeys incomplete.

## Scope / DoD Check

- [x] Map every selling path by route guard, including admin children, redirects, callbacks and errors.
- [x] Separate reusable UI, intentional restrictions, mismatches, opening decisions and required acceptance.
- [x] Keep dated host evidence separate from local static checks. No server access or runtime tests.

## Reference Documents (Tier 0-2)

Injected via [handoff](WI-20261219-ATS-017-handoff.md) for REQ-20261219-ATS-008 under `.claude/config/context-injection-rules.json`, qa-fe, static readiness review.

| Tier | Input pointers | Purpose |
| --- | --- | --- |
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` | Scope, evidence and nomenclature |
| 1 | `docs/policies/{security-policy,quality-gates}.md` | Access and acceptance boundaries |
| 2 | `docs/index.md`, `docs/ui/atstudio-front-list.md`, `deliverables/user/REQ-20261219-ATS-008.md`, REQ-20261104-ATS-002, REQ-20261212-ATS-001/002, REQ-20261213-ATS-019, WI-20261213-ATS-130 evidence, `frontend/src`, `src/main`, `scripts/deployment` | Source, product decisions and host checkpoints |

## Evidence Pointers

Only this pack and [the Korean summary](../user/WI-20261219-ATS-017-summary.md) were authored. UI paths below start at `frontend/src`. Java paths start at `src/main/java/com/atstudio/atstudio`.

### Route census

`router/index.tsx` 107–236 and final router selection, `router/SubscriberRoute.tsx` 14–73. B2 wraps the same selling route tree in `TrialSessionBoundary`. Listening and pilot have another tree. These guards describe navigation. Server authorization must be checked independently.

| Guard | Count | Paths |
| --- | ---: | --- |
| Public and auth entry | 15 | `/`, `/tracks`, `/tracks/:trackId`, `/albums`, `/albums/list`, `/albums/:albumId`, `/subscriptions`, `/notices`, `/notices/:noticeId`, `/marketing/unsubscribe`, `/login`, `/signup`, `/email-verify`, `/password-reset`, `/social-login/:provider` |
| Minimum USER | 11 | `/complete-profile`, `/profile`, `/likes`, `/play-history`, `/licenses`, `/licenses/:licenseId`, `/subscriptions/manage`, `/whitelist-channels`, `/questions`, `/questions/new`, `/questions/:questionId`. The list redirects a recognised admin to the admin queue. |
| Subscriber check | 4 | `/playlists`, `/playlists/:playlistId`, `/playlists/:playlistId/edit`, `/downloads`. Inactive access can hide history while license routes remain reachable. |
| USER only | 4 | `/marketing/preferences`, `/subscriptions/checkout`, `/subscriptions/checkout/success`, `/subscriptions/checkout/fail`. Admin denial routes to `/admin/payments`. |
| BUSINESS user | 2 | `/company-certification/apply`, `/company-certification/status` |
| Errors | 2 | `/error`, `*` |
| ADMIN parent | 1 | `/admin` and one additional pathless index redirect to dashboard |
| ADMIN sidebar under `/admin/` | 16 | `dashboard`, `track-manage`, `tracks/upload`, `albums`, `users`, `subscriptions`, `user-subscriptions`, `payments`, `whitelist-channels`, `licenses`, `questions`, `company-certifications`, `tags`, `notices/new`, `mail-campaigns`, `settings` |
| ADMIN deep links under `/admin/` | 4 | `tracks/:trackId/edit`, `albums/new`, `albums/:albumId/edit`, `notices/:noticeId/edit` |

The declarations yield 56 distinct page components including two error pages. Three checkout paths share a component. The parent layout adds no page. The August `docs/ui/atstudio-front-list.md` 20–34 count of 53 predates these declarations. `layouts/Header.tsx` 22–43 carries Home, Tracks, Albums, Plans and Notices, plus Questions, Likes, Playlists, Download history and Licenses for the member, Questions and Admin for the administrator. `layouts/AdminLayout.tsx` 19–35 lists the 16 destinations above. Menu visibility alone cannot establish write access.

### Cutover findings and acceptance

| Priority | Source observations | Required proof or decision |
| --- | --- | --- |
| Before sales | `config/appMode.ts` 3–12 ties the download pause to B2. Check `api/downloads.ts` 168, TrackRow 162/188, TrackDetailPage 232, LikeListPage 353, PlaylistDetailPage 385, PlayerBar 948/1194, LicenseListPage 205–302, DownloadHistoryPage 522–675. Proxy enforcement has separate deployment state. | Retain the client hold across builds and rollback until explicitly released. Check first, repeat, bulk, direct and stale UI paths, no quota or license change, continued playback and seeking. Before charging, decide when the promised benefit can be supplied. |
| Before sales | `pages/public/SubscriptionPlanPage.tsx` 63–149 has three tiers but the regular FAQ refers to Pro, company approval and continued license validity. TrackDetailPage 331–350 also uses Pro. HomePage 306–308 advertises unlimited use. `pages/subscriber/SubscriptionPaymentPage.tsx` 40–46 narrows post-expiry use to previously lawfully published content. | Use a single approved plan-to-rights table for home, details, FAQs, checkout, receipts and licenses. Separate monthly quotas, existing publications, new works and re-download eligibility. Verify each tier, both billing cycles, five confirmations, next charge and cancellation. |
| Before sales | `layouts/MainLayout.tsx` 111–128, `components/TrialPolicyLinks.tsx` 5–13, `pages/auth/SignupPage.tsx` 65–84, 135, 199–203, 390 and 442–518. Trial terms, privacy, business links and age checks are B2-only. Regular company phone inputs return in signup, SocialCompleteProfilePage 176/320 and ProfilePage 317/461/641. | Supply final published links and matching consent versions. Decide age policy and field collection before re-enabling. Check ordinary and social enrollment, incomplete settings, refusal and optional consent. Provider buttons depend on capabilities. |
| Before sales | ProfilePage 499 exposes trial withdrawal only. `controller/UserController.java` 60 and `service/UserService.java` 179–240 implement the profile deletion endpoint and regular branch. | Supply and test the regular member exit path, active subscription, post-exit login, data disposition and history. Keep trial purge and paid withdrawal separate. |
| Before sales | SubscriptionPaymentPage 478–493 rejects LIVE in B2. The same branch does not require LIVE in regular mode. Pilot grant checks are mode-dependent in SubscriptionPlanPage 237 and SubscriptionManagePage 388/463. | Enforce coherent frontend, server and provider environment. Require proof that test accounts, grants, keys, pending orders and entitlements cannot enter paid operation. Test success, failure, cancelled flow and reload without double processing. |
| Before sales | `router/TrialSessionBoundary.tsx` and `store/authStore.ts` 55–82, 219, 324 guard B2 cross-tab state. `api/client.ts` 47, 68, 136 and 205 contain mode-dependent checks. | Exercise account A to B switching, logout and delayed refresh across tabs, including late payment returns. Reduced coverage is a reason to retest. No observed cross-account disclosure is claimed. |
| Before enabling each action | UserManagePage 156/216/363 exposes role changes outside B2. MailCampaignsPage 234/279/392 restores marketing controls. CompanyCertApplyPage 42/191–202, CompanyCertManagePage 512 and SiteSettingsPage 86 change the evidence workflow. | Keep privileged writes, marketing and real document intake independently controlled. Require authorized role, consent and opt-out, approved upload policy and synthetic review tests. No real dispatch or role change in this audit. |
| Clarify external state | WhitelistChannelPage 497 labels `exportedAt` as external delivery. `service/AdminWhitelistChannelService.java` 185, 215–223 marks export during CSV creation. | Label export separately from operator submission and agency acceptance. Confirm the actual registration process before offering this benefit. |
| Keep existing mode semantics | TrackManagePage 283–304, 372–447 and 471–486 uses public selection only in listening mode. Selling already uses active state. Removal has broader consequences than deactivation. | Check active and inactive tracks, existing evidence links and admin edit behavior. No new publication flag or destructive exercise is needed. |

### Dated evidence

Prior project records WI-20261213-ATS-104 and 121 document B2 administrator views and selected read paths. WI-20261213-ATS-117 covers local examples. [WI130 · public summary](../../docs/registry/git-checkpoint-20261223.md#december-13-b2-restrictions) supersedes earlier download availability. [WI013](WI-20261219-ATS-013-evidence-pack.md) and [WI014](WI-20261219-ATS-014-evidence-pack.md) document later B2 host and standby checks. None demonstrates paid-mode writes, LIVE acceptance or the current status of external providers.

## Commands & Outputs

- `git rev-parse HEAD` and scoped Git status established the baseline above with no tracked frontend delta.
- PowerShell `Get-Content` on `frontend/src/router/index.tsx`, isolate `const sellingRoutes: RouteObject[] = [` through the next `function pilotUser`. Regex `path: '([^']+)'` returns 59. Distinct `<([A-Za-z]+Page)\b` component names return 56.
- `rg -n 'isB2TestMode|audioDownloadsPaused|isListeningMode' frontend/src` and focused source reads establish the mode branches above.

## Tests

Static route extraction and source comparison only. No build, browser, remote, provider or data operation was performed in this WI.

## Risks / Rollback

No runtime rollback is required. Retain current B2 protections. A future rollout needs matched UI, API, payment environment and proxy settings plus isolated recovery rehearsal. Hand off the blockers to WI-20261219-ATS-020.
