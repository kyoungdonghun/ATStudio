# Evidence Pack · WI-20261220-ATS-123

## Summary

Original ⑭ and ⑮. The packaged pricing workflow admits synthetic requests only. A restricted external TEST entry and independent activation checks are still required. Keep original ⑱ on HOLD.

## Scope / DoD check

- [x] Compute the exact difference between the controller inventory and pricing routes. Classify owners, reuse and risks.
- [x] Match selling pages, release entry points, proxy, application and provider boundaries.
- [x] Specify the smallest next TEST case, failure behavior and authorization dependencies.

## Reference documents

[Handoff](WI-20261220-ATS-123-handoff.md) · [REQ](../user/REQ-20261220-ATS-031.md) · [Korean summary](../user/WI-20261220-ATS-123-summary.md). MA injection per `.claude/config/context-injection-rules.json`, sa, architecture and release review.

| Tier | References | Use |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md | Scope and evidence conventions |
| 1 | docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md | Roles and release decisions |
| 2 | docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md | Decision entry, evaluation and UI context |

[Design](../user/WI-20261220-ATS-024-summary.md), earlier local WI-057–100 in the handoff, [101 inventory](WI-20261220-ATS-101-evidence-pack.md), [102 service review](WI-20261220-ATS-102-evidence-pack.md), [104 baseline](../user/WI-20261220-ATS-104-summary.md), [108](WI-20261220-ATS-108-evidence-pack.md), [112](WI-20261220-ATS-112-evidence-pack.md) and [114](WI-20261220-ATS-114-evidence-pack.md)–[116](WI-20261220-ATS-116-evidence-pack.md) are dated predecessors. [117](WI-20261220-ATS-117-evidence-pack.md) owns the revised local renewal-control package. [119](WI-20261220-ATS-119-evidence-pack.md) covers separate synthetic closure, migration and same-server restoration. [122](WI-20261220-ATS-122-evidence-pack.md) tested candidate classes. None establishes external TEST acceptance of the reviewed JAR.

## Evidence pointers and patch

Windows, 2026-12-20 KST around 23:03–23:08. Local main `207627434fa350a8908f9d4eb02d1115a9ce9496` plus concurrent working files. Added only this report and the linked summary. Source shorthand below uses `com/atstudio/atstudio` under the main, salesCandidate or salesRelease Java trees.

### Entry and activation

1. [Gradle](../../build.gradle#L157) separates ordinary, B2, payment-off salesCandidate and salesRelease. [SalesDomain](../../src/main/java/com/atstudio/atstudio/config/SalesDomain.java#L15) rejects mixed markers. [AtStudioApplication](../../src/main/java/com/atstudio/atstudio/AtStudioApplication.java#L9) refuses direct release startup. [SalesRelease](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesRelease.java#L16) accepts no arguments for HOLD or exactly one of three local modes. HOLD exposes the capability response on loopback, without Spring. There is no external restricted sales service entry in this launcher.
2. [RestrictedSales](../../src/salesRelease/java/com/atstudio/atstudio/config/RestrictedSales.java#L41) removes system properties and environment sources, disables command-line properties and uses a synthetic map. Lines 96–209 pin a loopback database, receipts, storage, local policy text, transient JWT and billing material, inert credentials, disabled workers and dispatch. Lines 297–385 enforce receipt, DB, method, member, media and capability checks per request. [SalesJourney](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesJourney.java#L77) substitutes local SMTP and issue, charge and key deletion. Refund and order lookup remain inert. Lines 99–150 and 356–412 restrict signup, quote, mock auth, plan, owner and file. JOURNEY capabilities are synthetic.
3. [Vite](../../frontend/vite.config.ts#L123) binds local release IDs, route manifests and a local SDK alias. [Storefront](../../frontend/src/salesRelease/storefrontEntry.ts#L4), [request guard](../../frontend/src/api/client.ts#L86), [relay](../../scripts/validation/sales_storefront_relay.py#L38) and [app](../../src/salesRelease/java/com/atstudio/atstudio/config/IntegratedRoutes.java#L63) enforce origin, markers and route sets across layers. The [integrated nginx template](../../scripts/deployment/sales_integrated.conf.in#L52) is loopback with 125 routes through [sales_integrated.py](../../scripts/deployment/sales_integrated.py#L44). No propagation to this template follows from the 132 pricing routes.
4. [B2 launch](../../scripts/deployment/b2_release_check/runtime.py#L12) selects a B2 JAR, trial ledger and scheduled jobs. [B2TestRelease](../../src/main/java/com/atstudio/atstudio/config/B2TestRelease.java#L21) checks TEST key shapes, callback site, five endpoints, policy binding, password login and authenticated mail. [B2TrialService](../../src/main/java/com/atstudio/atstudio/service/B2TrialService.java#L94) checks enrollment, current consent and protected pilot grants. Reuse validation ideas only. B2 omits the two candidate additions and recording POST. The ordinary [checkout](../../frontend/src/pages/subscriber/SubscriptionPaymentPage.tsx#L1175) recognizes both key environments and accepts a missing quote in TEST. Require an actual quote and TEST-only mode in both layers. The [offline preflight](../../scripts/deployment/toss_sales_preflight.py#L23) checks input shape, not merchant ownership or successful billing.

### Exact held inventory

[SecurityConfig](../../src/main/java/com/atstudio/atstudio/config/SecurityConfig.java#L31) plus controller and service guards define the base role. P means public route, M authenticated self, U USER excluding ADMIN, B business USER workflow, A ADMIN. These labels do not authorize access through the pricing release. All 39 have main controller mappings. One is B2-only. Of the other 38, keep direct account withdrawal closed and review 37 independently for inclusion. The table names code to reuse and proposed checks, with no assertion that the operations passed. The 16, 8, 6, 3, 3, 3 groups match the summary. Five maintenance and listening-catalog actions in `sales_integrated.EXTRA_HOLDS` are outside the 171.

| Method and route | Actor and saved work | Release decision or next test |
|---|---|---|
| `DELETE /api/payments/billing-agreements/me` | U · BillingAgreementApplicationService | Keep distinct from cancelling renewal. Reconcile pending charges and provider deletion. |
| `PUT /api/user-subscriptions/me` | M · UserSubscriptionService | Test charged upgrade versus scheduled change with price, ownership and idempotency. |
| `POST /api/admin/subscriptions/{planId}/price-changes` | A · PricingConsentService | Schedule a version once. Verify notices, member choices and resulting charge. |
| `POST /api/admin/payments/refunds` | A · AdminPaymentRefundService | Check prior use, reservation and refund eligibility against the original payment. |
| `POST /api/admin/payments/refunds/{refundId}/approve` | A · same | Verify operator authority, mutable usage and approved amount. |
| `POST /api/admin/payments/refunds/{refundId}/execute` | A · same | Recheck hold, single provider submission, ambiguous outcome and receipt. |
| `POST /api/admin/payments/entitlement-corrections` | A · AdminPaymentEntitlementCorrectionService | Link the correction to payment evidence. |
| `POST /api/admin/payments/entitlement-corrections/{correctionId}/approve` | A · same | Check current rights, actor and duplicate approval. |
| `POST /api/admin/payments/entitlement-corrections/{correctionId}/execute` | A · same | Apply once, preserve existing history and limit future use. |
| `POST /api/admin/user-subscription-corrections` | A · AdminSubscriptionCorrectionService | Verify target, reason and concurrent pending correction. |
| `POST /api/admin/user-subscription-corrections/{correctionId}/approve` | A · same | Recheck authorizations and period. |
| `POST /api/admin/user-subscription-corrections/{correctionId}/execute` | A · same | Reject stale terms, compare corrected grants and audit. |
| `POST /api/admin/payments/settlements/import` | A · AdminPaymentSettlementService | Restrict CSV scope and verify duplicate attempt recovery. |
| `POST /api/admin/payments/settlements/reconcile` | A · same | Compare missing settlements with synthetic statements first. |
| `PUT /api/admin/payments/settlements/{settlementId}/ignore` | A · same | Require reviewed exclusions and retained trace. |
| `PUT /api/admin/payments/reconciliation-incidents/{incidentId}/status` | A · AdminPaymentIncidentService | Verify status transitions and audit independently of payment outcome. |
| `POST /api/auth/resend-verification` | P · EmailService | Verify one designated recipient, retry limits and failed submission recovery. |
| `POST /api/auth/forgot-password` | P · EmailService | Test uniform responses, recipient restriction and old-token recovery. |
| `POST /api/auth/reset-password` | P · EmailService | Test one use, expiry and session invalidation. |
| `POST /api/auth/social/{provider}` | P · auth/AuthService, OAuth2Service | Defer provider credentials and callback approval. Review age and consent parity. |
| `PUT /api/users/me/marketing` | U · MarketingPreferenceService | Require current optional consent, test withdrawal before targeting. |
| `POST /api/marketing/unsubscribe` | P · MarketingPreferenceService | Validate scoped link before any marketing rollout. Preserve opt-out. |
| `POST /api/admin/mail-campaigns` | A · CampaignService | Hold audience and approved content separately from account notices. |
| `POST /api/admin/mail-campaigns/{id}/publish` | A · CampaignService | Recheck opt-outs, operator scope, budget and duplicate fan-out. |
| `POST /api/users/me/trial-consent` | U · UserService.acceptTrial | B2 only. Exclude from sales permanently. |
| `DELETE /api/users/me` | M · UserService.withdraw | Keep immediate erasure blocked. Use private request intake and review first. |
| `PUT /api/users/me/password` | M · UserService | Test credential confirmation and refreshed session behavior. |
| `PUT /api/users/me/complete-profile` | M · UserService | Pair with social signup only after policy and eligibility checks. |
| `PUT /api/users/{userId}` | A · UserService | Check role changes, current authority and last-admin protection. |
| `PUT /api/admin/settings/{key}` | A · SiteSettingService | Limit to approved keys, reject reserved or aliased settings. |
| `POST /api/company-certifications` | B · CompanyCertificationService | Test applicant ownership and protected documents. |
| `POST /api/company-certifications/me/documents` | B · same | Test permitted resubmission states, scoped files and cleanup. |
| `PUT /api/company-certifications/{certificationId}` | A · same | Check approval, rejection and purchase eligibility at prepare and confirm. |
| `POST /api/tracks` | A · TrackService | Isolate upload, worker and recording approval before offering the catalog. |
| `POST /api/tracks/admin/{trackId}/audio-processing/retry` | A · TrackController | Check generation and single worker behavior on retry. |
| `DELETE /api/tracks/{trackId}` | A · TrackService | Hold removal until linked files, rights and rollback are proven. |
| `POST /api/whitelist-channels/{channelId}/request` | M · WhitelistChannelService | Test owner, paid period, frozen quota and repeated request. |
| `PUT /api/admin/whitelist-channels/{channelId}/status` | A · AdminWhitelistChannelService | Audit state and manual external outcome separately. |
| `POST /api/admin/whitelist-channels/export` | A · AdminWhitelistChannelService | Review permitted recipients and CSV fields before any disclosure. |

[UserService](../../src/main/java/com/atstudio/atstudio/service/UserService.java#L131) rejects trial consent outside B2. At review time concurrent WI-125 sources added a sales rejection before the ordinary withdrawal branch at lines 179–245. The ordinary branch can delete download and license rows. [QuestionService](../../src/main/java/com/atstudio/atstudio/service/QuestionService.java#L47) recognizes a specific private deletion ticket, serializes active duplicate requests and retains the member records. This is intake only. Preserve unused-term and refund review before processing. WI-125–128 own the change and its new package checks. No inference that WI-117 contains it. [Channel request](../../src/main/java/com/atstudio/atstudio/service/WhitelistChannelService.java#L121) enforces ownership and period quota. [External registration](../../docs/design/usecase/whitelist.md#L6) is manual.

### Proposed minimum external TEST and stop conditions

- Build a distinct restricted entry in the sales release and pair it with an HTTPS same-origin web build, actual SDK, callbacks and exact proxy method allowlist. Keep all local entry guards. Before serving requests or scheduling, compare release hashes, launch identity, effective TEST merchant and credentials against independent approved references, trusted origin, migrated schema and receipt, separate DB and storage, durable JWT and billing key ring across restart. Refuse mixed, stale, LIVE or unapproved inputs. Do not seed or reset on restart. Use one designated adult USER and a separate ADMIN in an isolated scope. Validate account identity, recipient, product, transaction count, amount, window and cost before any external effect. Deny nonparticipants, mixed roles on member payment, other owners and real originals.
- Require versioned signup text, marketing optional, and a separate purchase policy. [ConsentPolicyProperties](../../src/main/java/com/atstudio/atstudio/config/ConsentPolicyProperties.java#L32) binds three documents. [SignupPage](../../frontend/src/pages/auth/SignupPage.tsx#L152) groups storefront with B2 for age input. [UserService](../../src/main/java/com/atstudio/atstudio/service/UserService.java#L504) requires the declaration only for B2, plus the separate local buyer check above. One declaration cannot verify adult status. Reject signup below 14 and purchases at ages 14–18 or unknown eligibility. Guardian verification implementation remains deferred. [SalesOrderEvidence](../../src/salesCandidate/java/com/atstudio/atstudio/service/SalesOrderEvidence.java#L37) snapshots terms, accepts five confirmations and renewal consent and checks quote ownership. Lines 388–389 still use candidate version constants. Bind approved versions before external use.
- First rehearse failure cases offline. For a separately authorized external run, restrict signup, verify email and login to the designated account. Use the month-only individual STANDARD case at KRW 9,900 as a proposed ceiling for one test order. Follow [prepare](../../src/main/java/com/atstudio/atstudio/service/BillingAgreementApplicationService.java#L101), [consent and SDK](../../frontend/src/pages/subscriber/SubscriptionPaymentPage.tsx#L709), success or fail return, [confirm and owner outcome](../../src/main/java/com/atstudio/atstudio/controller/PaymentController.java#L61). Match one approval to order, receipt, period and notice. Use only synthetic media. Inspect the provider adapter in `service/payment/provider/recurring/TossBillingProvider.java` lines 60–253 for issue, charge, revoke, cancellation and lookup. Use independent test limits for negative and refund cases.
- Do not carry all 132 routes forward. [Owner outcome](../../src/main/java/com/atstudio/atstudio/service/PaymentRecoveryReadService.java#L34) is local. In contrast, the listed admin GET `/api/admin/payments/reconciliation` calls [diagnosis](../../src/main/java/com/atstudio/atstudio/service/AdminPaymentReadService.java#L75), which can [query multiple provider orders](../../src/main/java/com/atstudio/atstudio/service/PaymentReconciliationService.java#L162). Scope lookup separately. Unknown results stop resubmission until reconciled. Test refund reservation, changed usage, approval and one execution separately via [SalesRefundPolicy](../../src/salesCandidate/java/com/atstudio/atstudio/service/SalesRefundPolicy.java#L194).
- [EmailService](../../src/main/java/com/atstudio/atstudio/service/EmailService.java#L218) can use direct NCP outside B2 or ordinary SMTP. Only B2 uses its forced authenticated relay branch. Require the approved restricted mail path for sales TEST. [Relay policy](../../deploy/single-vps/restricted-mail/relay.py#L187) needs independent activation, specified recipient hashes, interval and caps. Billing and operational notices have additional gates and operator identity. Account submission, outbox creation, relay acceptance, provider acceptance and inbox receipt need separate evidence. [BillingMailDispatcher](../../src/main/java/com/atstudio/atstudio/service/mail/BillingMailDispatcher.java#L18) needs both switches, approved sender and contact, external delivery and [authenticated loopback SMTP](../../src/main/java/com/atstudio/atstudio/service/mail/AuthenticatedBillingRelay.java#L20). Its TEST disclaimer branch is B2-specific. Check wording and permitted templates before delivery. [Global scheduling](../../src/main/java/com/atstudio/atstudio/config/BackgroundTasksConfiguration.java#L14) can also register [automatic renewal](../../src/main/java/com/atstudio/atstudio/service/SubscriptionScheduler.java#L68). Isolate mail dispatch from billing and campaign schedules, enforce one owner and retain ambiguous claims.

## Commands, outputs and tests

Read-only Git identity, PowerShell source searches and static Python checks from the repository root with `python -B -`. The comparison uses the same selling-router boundary as WI-101. For the recorded JAR snapshot the route resource matched byte for byte.

~~~python
from pathlib import Path
from zipfile import ZipFile
from collections import Counter
import sys,re,hashlib
sys.path.insert(0,'scripts/deployment')
import sales_integrated as i,b2_nginx as b
x=set(i.base.inventory())
p=i.ROUTES.with_name("pricing-routes.txt").read_bytes()
P=set(p.decode().splitlines())
J=set(i.ROUTES.with_name("journey-routes.txt").read_text().splitlines())
I=set(i.ROUTES.read_text().splitlines())
assert I < J < P < x
h=x-P
print("I/J/P/all/held",len(I),len(J),len(P),len(x),len(h))
print("pricing-only", sorted(P-J))
print(Counter(i.policy(i.ROUTES.read_bytes())[v] for v in h))
def concrete(t):
 return re.sub(r':\w+|\{\w+\}', '1',t.replace('{key}','COMPANY_CERT_GUIDE').replace('{provider}','google').replace(':provider','google'))
def b2(t):
 m,url=t.split()
 u=concrete(url)[5:]
 return any(m in methods.split() and re.fullmatch(b._pattern(routes),u) for methods,routes in b._API.items()) or m=='GET' and u in ['tracks/1/download','tracks/1/stream','auth/verify-email']
print("B2 absent",sorted(t for t in x if not b2(t)))
assert set(t for t in x if not b2(t))==i.base.SALES_POSTS|{i.base.RECORDING}
s=Path("frontend/src/router/index.tsx").read_text(encoding="utf8")
u=s.splitlines()[:314]
spa={a if a.startswith("/") else "/admin/"+a for a in re.findall(r"path: '([^']+)'","\n".join(u)) if a!='*'}
assert spa==set(i.PAGES) and all(re.fullmatch('/'+b._pattern(b._UI),concrete(a)) and re.fullmatch(i.pattern(a),concrete(a)) for a in spa)
print("paths/admin",len(spa),len([k for k in spa if k.startswith('/admin')]))
f,=Path("build/sales-journey18-java/libs").glob("*-sales-release.jar")
with ZipFile(f) as z:
 assert z.read('BOOT-INF/classes/pricing-routes.txt')==p
 print(z.read('BOOT-INF/classes/atstudio-sales-release-id').decode(),hashlib.sha256(f.read_bytes()).hexdigest(),hashlib.sha256(p).hexdigest())
rows=re.findall(r'^\| `((?:POST|PUT|DELETE) /api/[^\x60]+)` \|',Path('deliverables/agent/WI-20261220-ATS-123-evidence-pack.md').read_text(encoding='utf8'), re.M)
assert len(rows)==39 and set(rows)==h
~~~

Result at review time, integrated 125, journey 129, pricing 132, inventory 171, held 39. B2 patterns omit purchase consent, annual refund preview and recording registration. Representative named SPA paths 58 including 21 admin. The in-app wildcard is excluded. The `ats-local-18-20261220` JAR SHA-256 was `c72ee72b710c169a4b563d52d32265befca71af391d496655d76d2a73bac8b93`, pricing manifest `c7c4e08b1550de854ae2626cd8b886252971ea6be6f68468098c1c45ef0e7f3e`. The repeated comparison at 23:07 matched all 39 documented rows with no additions or duplicates. The JAR at the same path had changed to [WI-125](WI-20261220-ATS-125-evidence-pack.md) SHA-256 `5c1cc4a705970e4fa0a3c789568170f281d9c871958cfeddb4768023eb026d01`. Its ID and pricing manifest remained identical. Keep browser results tied to the corresponding digest. No build, application test, browser, protocol exchange, credentials, network, service operation or real data in this WI.

## Risks, rollback and follow-up

Keep production, pilot and backup schedules unchanged. Supersede only these two reports for updated evidence. No runtime rollback. WI-121 should aggregate the subsequent exact-package tests separately and retain the external TEST and ⑱ holds.
