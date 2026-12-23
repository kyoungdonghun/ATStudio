# Evidence Pack · WI-20261220-ATS-101

## Summary

Original ⑭, local Windows source survey by qa-fe on 2026-12-20 KST, main 207627434fa350a8908f9d4eb02d1115a9ce9496 plus working files. Historical local labels 15–19 are parts of ⑭. No operational readiness sign-off.

## Scope / DoD Check

- [x] Count the selling router, inherited guards and named proxy paths.
- [x] Compare method and path pairs, missing actions, local restrictions and B2.
- [x] Identify UI defects and separate source evidence from past trials.

## Reference Documents

[REQ-031](../user/REQ-20261220-ATS-031.md) · [handoff and injection list](WI-20261220-ATS-101-handoff.md). Context per .claude/config/context-injection-rules.json, qa-fe review. Tier 0 core, development, documentation, glossary and frontend standards. Tier 1 quality, security, access and versioning policies. Tier 2 docs/index.md, evaluation template and React guidance. [UI inventory](../../docs/ui/atstudio-front-list.md) gives the counting convention. Its older 53 visuals and 56 path declarations undercount the current selling router.

## Evidence Pointers

The [router](../../frontend/src/router/index.tsx#L113) has 59 selling path declarations including the in-app wildcard (NotFoundPage), one additional admin index redirect and 56 distinct Page names including error pages. Neither listening routes nor the older diagnostic /sales-lab add selling screens. Each row below matches both [B2 template](../../scripts/deployment/b2_nginx.py#L66) and [local relay](../../scripts/validation/sales_storefront_relay.py#L28) page patterns for representative parameters. The two matchers differ in accepted parameter spellings. "/admin" is the parent with a dashboard redirect. The wildcard has no proxy fallback. Equality of shells says nothing about button success.

Router line is the source locator. Public means no route guard, U means minimum USER, S SubscriberRoute, P exactly USER, B BUSINESS USER and A inherited ADMIN. Available actions describe source paths with normal guards still applicable. Hold means deliberately unavailable in this mode. Fixture means only a synthetic scenario. No live screen testing in this WI.

| Line | Path | Guard | Local storefront behavior and limits |
|---:|---|---|---|
| 170 | `/` | Public | Home, discovery and plan link |
| 171 | `/tracks` | Public | List, search, filter, stream, likes and playlist controls. Download fixture only |
| 172 | `/tracks/:trackId` | Public | Detail, stream and collections. Track 1 download only. Review final rights copy |
| 173 | `/albums` | Public | Album image grid and favorites |
| 174 | `/albums/list` | Public | Album list view |
| 175 | `/albums/:albumId` | Public | Album tracks, streaming and favorites |
| 176 | `/subscriptions` | Public | Plan comparison. Only eligible fixture Standard monthly or yearly checkout |
| 177 | `/notices` | Public | Notice list |
| 178 | `/notices/:noticeId` | Public | Published detail and attachments. Authorized notice deletion |
| 180 | `/marketing/unsubscribe` | Public | Hold before token consumption |
| 184 | `/marketing/preferences` | P | Hold preferences change even though own marketing read exists |
| 189 | `/login` | Public | Password login, session refresh and logout. Social login and reset links suppressed |
| 190 | `/signup` | Public | Fixture individual registration and policy checks. Business and optional marketing opt-in disabled |
| 192 | `/email-verify` | Public | Fixture token confirmation. Resend hidden |
| 195 | `/password-reset` | Public | Hold forgot and reset submissions |
| 196 | `/social-login/:provider` | Public | Hold social callback |
| 198 | `/complete-profile` | U | Hold social profile completion |
| 203 | `/playlists` | S | List, capacity and create |
| 204 | `/playlists/:playlistId` | S | Read, add tracks individually or batch, remove, sort and delete |
| 206 | `/playlists/:playlistId/edit` | S | Edit playlist metadata |
| 215 | `/profile` | U | Own profile and edit. Password, marketing, withdrawal and trial consent changes held |
| 216 | `/likes` | U | List and toggle track and album favorites |
| 217 | `/play-history` | U | Client play history, no corresponding server history endpoint |
| 218 | `/licenses` | U | Own licenses and period list. Renewal history across two periods unverified |
| 219 | `/licenses/:licenseId` | U | Own license detail, fixture rights only |
| 220 | `/downloads` | S | History and downloaded IDs. Repeat download subject to fixture and proof |
| 222 | `/subscriptions/checkout` | P | Local consent, prepare and simulated confirm only. No arbitrary buyer or plan |
| 226 | `/subscriptions/checkout/success` | P | Shared checkout return and order outcome. External provider callback unverified |
| 230 | `/subscriptions/checkout/fail` | P | Shared checkout failure handling. External failure unverified |
| 234 | `/subscriptions/manage` | U | Read subscription and price decisions. Cancel, reactivate, switch and revoke billing held |
| 237 | `/whitelist-channels` | U | Channel CRUD and primary. Registration request held despite eligible button |
| 239 | `/company-certification/apply` | B | Hold company application |
| 242 | `/company-certification/status` | B | Own status. Supplement submission and reapplication held. No fixture business signup |
| 244 | `/questions` | U | List questions, redirect stored ADMIN to management |
| 258 | `/questions/new` | U | Create question subject to attachment policy |
| 267 | `/questions/:questionId` | U | Read, attachment and authorized delete |
| 270 | `/error` | Public | Server error display |
| 277 | `/admin` | A | Index redirects to dashboard |
| 282 | `/admin/tracks/upload` | A | Upload page mounts. Integrated file submission disabled and batch is playback hydration |
| 283 | `/admin/tracks/:trackId/edit` | A | Metadata and thumbnail changes. Audio replacement blocked |
| 284 | `/admin/albums` | A | List and delete albums |
| 285 | `/admin/albums/new` | A | Create album, manage membership |
| 286 | `/admin/albums/:albumId/edit` | A | Edit, add, remove and reorder tracks |
| 289 | `/admin/dashboard` | A | Stats |
| 290 | `/admin/users` | A | List and detail. User modification held |
| 291 | `/admin/subscriptions` | A | Read plans. Price change creation held |
| 292 | `/admin/licenses` | A | User license list and detail |
| 293 | `/admin/questions` | A | List, detail, attachments, answer and status |
| 294 | `/admin/company-certifications` | A | List, detail and document reads. Decision held |
| 295 | `/admin/tags` | A | List, create, edit, deletion impact and delete |
| 296 | `/admin/track-manage` | A | Filter, metadata, thumbnail and processing reads. Retry and removal held. Recording API has no ordinary SPA binding |
| 297 | `/admin/user-subscriptions` | A | Subscription list and correction reads and preview. Create, approve and execute held |
| 299 | `/admin/payments` | A | Orders, agreements, payments, receipts, audits, incidents, imports, settlements, reconciliation, refunds and correction reads. Refund and entitlement previews only. Mutations held |
| 306 | `/admin/whitelist-channels` | A | List, recent batches and batch detail. Status and export creation held. External registration separate |
| 307 | `/admin/notices/new` | A | Create notice with attachment restrictions |
| 308 | `/admin/mail-campaigns` | A | Campaign and recipient reads. Draft creation and publication held |
| 309 | `/admin/notices/:noticeId/edit` | A | Load admin notice, edit with attachment restrictions |
| 310 | `/admin/settings` | A | Company guide read. Save held despite enabled button |

## Method inventory

[Controller scanner](../../scripts/deployment/sales_release.py#L41) counts 168 original method and template pairs plus two salesCandidate and one salesRelease additions. B2 column checks the [template](../../scripts/deployment/b2_nginx.py#L144) with representative values only. B2 download holds, capability flags, Spring role checks and pilot restrictions still apply. The three additions require separate proxy design before any cutover. The [integrated proxy](../../scripts/deployment/sales_integrated.py#L45) has 125 pairs. J adds four [journey](../../src/salesRelease/resources/journey-routes.txt) pairs, P adds one [pricing](../../src/salesRelease/resources/pricing-routes.txt) pair. I, J and P all appear in pricing mode (130 total, 127 original). H means held in all three sales lists (41). Neither the default relay nor the earlier nginx package automatically gains the pricing route.

[Client](../../frontend/src/api/client.ts#L72), [relay](../../scripts/validation/sales_storefront_relay.py#L128) and [app](../../src/salesRelease/java/com/atstudio/atstudio/config/RestrictedSales.java#L292) limit requests further. [SalesJourney](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesJourney.java#L99) binds the synthetic registration, paid proof, decisions and download. [Storefront entry](../../frontend/src/salesRelease/storefrontEntry.ts) checks local origin and release. A listed method alone cannot establish success.

| Controller action | B2 pattern | Sales |
|---|---|---|
| `GET /api/admin/mail-campaigns` | yes | I |
| `POST /api/admin/mail-campaigns` | yes | H |
| `GET /api/admin/mail-campaigns/{id}` | yes | I |
| `POST /api/admin/mail-campaigns/{id}/publish` | yes | H |
| `GET /api/admin/mail-campaigns/{id}/recipients` | yes | I |
| `GET /api/admin/payments/billing-agreements` | yes | I |
| `POST /api/admin/payments/entitlement-correction-preview` | yes | I |
| `GET /api/admin/payments/entitlement-corrections` | yes | I |
| `POST /api/admin/payments/entitlement-corrections` | yes | H |
| `GET /api/admin/payments/entitlement-corrections/{correctionId}` | yes | I |
| `POST /api/admin/payments/entitlement-corrections/{correctionId}/approve` | yes | H |
| `POST /api/admin/payments/entitlement-corrections/{correctionId}/execute` | yes | H |
| `GET /api/admin/payments/operation-audit-logs` | yes | I |
| `GET /api/admin/payments/orders` | yes | I |
| `GET /api/admin/payments/receipts` | yes | I |
| `GET /api/admin/payments/reconciliation` | yes | I |
| `GET /api/admin/payments/reconciliation-incidents` | yes | I |
| `PUT /api/admin/payments/reconciliation-incidents/{incidentId}/status` | yes | H |
| `POST /api/admin/payments/refund-preview/{paymentId}/annual` | no | I |
| `GET /api/admin/payments/refund-preview/{subscriptionPaymentId}` | yes | I |
| `GET /api/admin/payments/refunds` | yes | I |
| `POST /api/admin/payments/refunds` | yes | H |
| `GET /api/admin/payments/refunds/{refundId}` | yes | I |
| `POST /api/admin/payments/refunds/{refundId}/approve` | yes | H |
| `POST /api/admin/payments/refunds/{refundId}/execute` | yes | H |
| `GET /api/admin/payments/settlement-import-attempts` | yes | I |
| `GET /api/admin/payments/settlement-import-attempts/recovery` | yes | I |
| `GET /api/admin/payments/settlement-import-attempts/{attemptId}` | yes | I |
| `GET /api/admin/payments/settlements` | yes | I |
| `POST /api/admin/payments/settlements/import` | yes | H |
| `POST /api/admin/payments/settlements/reconcile` | yes | H |
| `PUT /api/admin/payments/settlements/{settlementId}/ignore` | yes | H |
| `GET /api/admin/payments/subscription-payments` | yes | I |
| `PUT /api/admin/settings/{key}` | yes | H |
| `GET /api/admin/stats` | yes | I |
| `POST /api/admin/subscriptions/{planId}/price-changes` | yes | H |
| `POST /api/admin/tracks/{trackId}/recording` | no | I |
| `GET /api/admin/user-subscription-corrections` | yes | I |
| `POST /api/admin/user-subscription-corrections` | yes | H |
| `GET /api/admin/user-subscription-corrections/open` | yes | I |
| `POST /api/admin/user-subscription-corrections/preview` | yes | I |
| `GET /api/admin/user-subscription-corrections/{correctionId}` | yes | I |
| `POST /api/admin/user-subscription-corrections/{correctionId}/approve` | yes | H |
| `POST /api/admin/user-subscription-corrections/{correctionId}/execute` | yes | H |
| `GET /api/admin/whitelist-channels` | yes | I |
| `POST /api/admin/whitelist-channels/export` | yes | H |
| `GET /api/admin/whitelist-channels/exports/recent` | yes | I |
| `GET /api/admin/whitelist-channels/exports/{batchID}` | yes | I |
| `PUT /api/admin/whitelist-channels/{channelId}/status` | yes | H |
| `GET /api/albums` | yes | I |
| `POST /api/albums` | yes | I |
| `DELETE /api/albums/{id}` | yes | I |
| `GET /api/albums/{id}` | yes | I |
| `PUT /api/albums/{id}` | yes | I |
| `POST /api/albums/{id}/tracks` | yes | I |
| `PUT /api/albums/{id}/tracks` | yes | I |
| `DELETE /api/albums/{id}/tracks/{trackId}` | yes | I |
| `POST /api/auth/forgot-password` | yes | H |
| `POST /api/auth/login` | yes | I |
| `POST /api/auth/logout` | yes | I |
| `POST /api/auth/refresh` | yes | I |
| `POST /api/auth/resend-verification` | yes | H |
| `POST /api/auth/reset-password` | yes | H |
| `POST /api/auth/social/{provider}` | yes | H |
| `GET /api/auth/verify-email` | yes | J |
| `GET /api/company-certifications` | yes | I |
| `POST /api/company-certifications` | yes | H |
| `GET /api/company-certifications/me` | yes | I |
| `POST /api/company-certifications/me/documents` | yes | H |
| `GET /api/company-certifications/{certificationId}` | yes | I |
| `PUT /api/company-certifications/{certificationId}` | yes | H |
| `GET /api/company-certifications/{certificationId}/documents/{documentId}` | yes | I |
| `GET /api/downloads/history` | yes | I |
| `GET /api/downloads/history/track-ids` | yes | I |
| `GET /api/licenses/me` | yes | I |
| `GET /api/licenses/{licenseId}` | yes | I |
| `GET /api/likes` | yes | I |
| `GET /api/likes/albums` | yes | I |
| `DELETE /api/likes/albums/{albumId}` | yes | I |
| `POST /api/likes/albums/{albumId}` | yes | I |
| `DELETE /api/likes/{trackId}` | yes | I |
| `POST /api/likes/{trackId}` | yes | I |
| `POST /api/marketing/unsubscribe` | yes | H |
| `GET /api/notices` | yes | I |
| `POST /api/notices` | yes | I |
| `DELETE /api/notices/{noticeId}` | yes | I |
| `GET /api/notices/{noticeId}` | yes | I |
| `PUT /api/notices/{noticeId}` | yes | I |
| `GET /api/notices/{noticeId}/admin` | yes | I |
| `GET /api/notices/{noticeId}/attachments/{attachmentId}` | yes | I |
| `POST /api/payments/billing-agreements/confirm` | yes | J |
| `POST /api/payments/billing-agreements/consent` | no | I |
| `DELETE /api/payments/billing-agreements/me` | yes | H |
| `GET /api/payments/billing-agreements/me` | yes | I |
| `POST /api/payments/billing-agreements/prepare` | yes | I |
| `GET /api/payments/orders/{orderID}/outcome` | yes | I |
| `GET /api/payments/subscription-upgrades/outcome` | yes | I |
| `GET /api/playlists` | yes | I |
| `POST /api/playlists` | yes | I |
| `GET /api/playlists/capacity` | yes | I |
| `DELETE /api/playlists/{playlistId}` | yes | I |
| `GET /api/playlists/{playlistId}` | yes | I |
| `PUT /api/playlists/{playlistId}` | yes | I |
| `POST /api/playlists/{playlistId}/tracks` | yes | I |
| `PUT /api/playlists/{playlistId}/tracks` | yes | I |
| `POST /api/playlists/{playlistId}/tracks/batch` | yes | I |
| `DELETE /api/playlists/{playlistId}/tracks/{trackId}` | yes | I |
| `GET /api/questions` | yes | I |
| `POST /api/questions` | yes | I |
| `DELETE /api/questions/{questionId}` | yes | I |
| `GET /api/questions/{questionId}` | yes | I |
| `POST /api/questions/{questionId}/answers` | yes | I |
| `GET /api/questions/{questionId}/attachments/{attachmentId}` | yes | I |
| `PUT /api/questions/{questionId}/status` | yes | I |
| `GET /api/settings/{key}` | yes | I |
| `GET /api/subscriptions` | yes | I |
| `GET /api/subscriptions/admin` | yes | I |
| `GET /api/subscriptions/{subscriptionId}` | yes | I |
| `GET /api/tags` | yes | I |
| `POST /api/tags` | yes | I |
| `GET /api/tags/admin` | yes | I |
| `GET /api/tags/available` | yes | I |
| `DELETE /api/tags/{tagId}` | yes | I |
| `PUT /api/tags/{tagId}` | yes | I |
| `GET /api/tags/{tagId}/deletion-impact` | yes | I |
| `GET /api/tracks` | yes | I |
| `POST /api/tracks` | yes | H |
| `GET /api/tracks/admin` | yes | I |
| `GET /api/tracks/admin/{trackId}` | yes | I |
| `GET /api/tracks/admin/{trackId}/audio-processing` | yes | I |
| `POST /api/tracks/admin/{trackId}/audio-processing/retry` | yes | H |
| `GET /api/tracks/admin/{trackId}/thumbnail` | yes | I |
| `POST /api/tracks/batch` | yes | I |
| `DELETE /api/tracks/{trackId}` | yes | H |
| `GET /api/tracks/{trackId}` | yes | I |
| `PUT /api/tracks/{trackId}` | yes | I |
| `GET /api/tracks/{trackId}/download` | yes | J |
| `GET /api/tracks/{trackId}/stream` | yes | I |
| `GET /api/user-subscriptions` | yes | I |
| `DELETE /api/user-subscriptions/me` | yes | H |
| `GET /api/user-subscriptions/me` | yes | I |
| `PUT /api/user-subscriptions/me` | yes | H |
| `GET /api/user-subscriptions/me/price-changes` | yes | I |
| `POST /api/user-subscriptions/me/price-changes/{changeId}/decision` | yes | P |
| `POST /api/user-subscriptions/me/reactivate` | yes | H |
| `GET /api/users` | yes | I |
| `POST /api/users` | yes | J |
| `DELETE /api/users/me` | yes | H |
| `GET /api/users/me` | yes | I |
| `PUT /api/users/me` | yes | I |
| `PUT /api/users/me/complete-profile` | yes | H |
| `GET /api/users/me/marketing` | yes | I |
| `PUT /api/users/me/marketing` | yes | H |
| `PUT /api/users/me/password` | yes | H |
| `POST /api/users/me/trial-consent` | yes | H |
| `GET /api/users/{userId}` | yes | I |
| `PUT /api/users/{userId}` | yes | H |
| `GET /api/users/{userId}/licenses` | yes | I |
| `GET /api/users/{userId}/licenses/{licenseId}` | yes | I |
| `GET /api/utils/check-email` | yes | I |
| `GET /api/utils/check-nickname` | yes | I |
| `GET /api/utils/check-phone` | yes | I |
| `GET /api/utils/download-count` | yes | I |
| `GET /api/utils/public-capabilities` | yes | I |
| `GET /api/utils/subscription-change-preview` | yes | I |
| `GET /api/whitelist-channels` | yes | I |
| `POST /api/whitelist-channels` | yes | I |
| `DELETE /api/whitelist-channels/{channelId}` | yes | I |
| `PUT /api/whitelist-channels/{channelId}` | yes | I |
| `PUT /api/whitelist-channels/{channelId}/primary` | yes | I |
| `POST /api/whitelist-channels/{channelId}/request` | yes | H |

Five separate non-sales API holds from sales_integrated.EXTRA_HOLDS are outside the 171. They cover GET storage integrity, GET audio analysis dry-run, GET and PUT listening catalog and POST listening catalog reconciliation. SPA forwarding and static thumbnail handling are separate. The relay permits matching artwork and separate streams. POST tracks/batch hydrates player records (TrackController.java:55). The recording editor exists in salesRelease/restricted.tsx:313, outside the ordinary selling router.

## Actionable gaps

1. [WhitelistChannelPage](../../frontend/src/pages/subscriber/WhitelistChannelPage.tsx#L505) uses the read-only candidate check. With a requestable channel, subscription and free slot, the integrated button calls [requestWhitelistRegistration](../../frontend/src/api/whitelistChannels.ts#L40) at line 284 of the page. The client rejects that POST. Preserve channel editing and primary selection. Disable the registration action with a reason and assert zero calls. CSV generation and external registration remain separate.
2. [SiteSettingsPage](../../frontend/src/pages/admin/SiteSettingsPage.tsx#L36) still offers save at line 101. [updateSetting](../../frontend/src/api/settings.ts#L15) uses a held PUT. Keep reload enabled and test that sales mode cannot present a writable guide. Test ordinary mode separately. Audit equivalent controls in payment operations, corrections, campaigns and approvals before counting their screens as usable.
3. [SubscriptionManagePage](../../frontend/src/pages/subscriber/SubscriptionManagePage.tsx#L1010) explicitly limits changes. [Signup](../../frontend/src/pages/auth/SignupPage.tsx#L260), [verification](../../frontend/src/pages/auth/EmailVerifyPage.tsx#L153), [profile](../../frontend/src/pages/subscriber/ProfilePage.tsx#L109) and [company](../../frontend/src/pages/subscriber/CompanyCertStatusPage.tsx#L220) exclude real account lifecycle steps. Preserve holds until policy and provider paths are decided. Exercise two paid periods, prior rights and repeat download with isolated fixtures before any broader claim.

## Commands & Outputs

git status --short --branch and git rev-parse HEAD identified the working tree. Static Python -B comparison below ran from the root. Use the same inputs to reproduce. Earlier shell brace and wildcard probes failed on PowerShell and were replaced by explicit files and rg globs.

~~~python
import sys,re,hashlib,pathlib
sys.path.insert(0,'scripts/deployment')
import sales_integrated as i,b2_nginx as b
Path=pathlib.Path
x=set(i.base.inventory())
p=set(i.ROUTES.with_name('pricing-routes.txt').read_text().splitlines())
q=set(i.ROUTES.read_text().splitlines())
j=set(i.ROUTES.with_name('journey-routes.txt').read_text().splitlines())
def concrete(path):
 return re.sub(r':\w+|\{\w+\}', '1',path.replace('{key}','COMPANY_CERT_GUIDE').replace('{provider}','google').replace(':provider','google'))
def b2(row):
 method,path=row.split()
 path=concrete(path)[5:]
 return any(method in methods.split() and re.fullmatch(b._pattern(routes),path) for methods,routes in b._API.items()) or method=='GET' and path in ['tracks/1/download','tracks/1/stream','auth/verify-email']
r=Path('frontend/src/router/index.tsx').read_text(encoding='utf8').splitlines()
spa={}
for n,line in enumerate(r[:314],1):
 m=re.search("path: '([^']+)'",line)
 if m and m[1]!='*':spa[m[1] if m[1].startswith('/') else '/admin/'+m[1]]=n
assert set(spa)==set(i.PAGES) and all(re.fullmatch('/'+b._pattern(b._UI),concrete(a)) for a in spa)
assert q<j<p<x
print(len(spa),len(q),len(j),len(p),len(x),[a for a in sorted(x) if not b2(a)])
assert len(set(re.findall(r'<(\w+Page)\b','\n'.join(r[165:314]))))==56
assert all(re.fullmatch(i.pattern(a),concrete(a)) for a in spa)

~~~

## Tests and limits

Only source inventory assertions ran here. [WI-057](WI-20261220-ATS-057-evidence-pack.md) covers earlier integrated routes and selected role checks. [WI-095](WI-20261220-ATS-095-evidence-pack.md) records pricing artifacts and synthetic browser cases. [WI-100](WI-20261220-ATS-100-evidence-pack.md) reports the later service regression and remaining renewed HTTP and browser history gap. These results belong to those owners and dates. No fresh package, server, browser, external transaction or backup checks. A dedicated runtime test is still required for each claimed workflow.

## Risks / Rollback

The two files added for WI-101 are this inventory and its [summary](../user/WI-20261220-ATS-101-summary.md). Supersede those reports if the baseline changes. No runtime rollback. WI-104 should carry the action holds, UI mismatches and original ⑱ stop forward.
