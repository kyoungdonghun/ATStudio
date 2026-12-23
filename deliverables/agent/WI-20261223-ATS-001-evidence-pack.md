# Evidence Pack · WI-20261223-ATS-001

## Summary

On 2026-12-23 KST, qa-integ mapped all 37 deferred operations to controller methods, ordinary roles, screens and release restrictions. All 37 stay closed in both the local pricing storefront and the designated PC trial. Three presentation issues and one missing standalone client action warrant separate treatment.

## Scope / DoD check

- [x] Recomputed 171 unique method and path pairs, 132 admitted at the pricing manifest layer and 39 excluded. Two exclusions remain out of scope. Checked all remaining 37 against the previous inventory and source.
- [x] Compared the same-origin relay, packaged pricing resources, application route check, frontend request guard, 58 named selling pages and the smaller PC trial scope.
- [x] Distinguished existing implementations from missing client coverage and customer decisions. Sent ranked local findings to MA. No permission change requested.

[Approved requirement](../user/REQ-20261223-ATS-001.md) · [handoff](WI-20261223-ATS-001-handoff.md) · [summary](../user/WI-20261223-ATS-001-summary.md)

## Reference documents (Tier 0–2)

The handoff supplied the following context under [.claude/config/context-injection-rules.json](../../.claude/config/context-injection-rules.json) for qa-integ, API contracts and cross-layer review, required tiers [0, 1]. Project tag ATS follows [.claude/config/workspace.json](../../.claude/config/workspace.json).

| Tier | Inputs | Purpose |
|---|---|---|
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` | Scope, source and reporting conventions |
| 1 | `docs/policies/{security-policy,quality-gates}.md`, `docs/architecture/system-design.md` | Access boundaries, review and evidence |
| 2 | `docs/index.md#current-decision-entry`, `.agents/skills/react-best-practices/AGENTS.md`, `docs/standards/frontend-standards.md` | Dated context and React guidance |
| 2 | [REQ-001](../user/REQ-20261223-ATS-001.md), [REQ-031](../user/REQ-20261220-ATS-031.md), [WI-121](../user/WI-20261220-ATS-121-summary.md), [WI-123](WI-20261220-ATS-123-evidence-pack.md), `deploy/`, `src/`, `frontend/`, `scripts/validation/` | Authorized review, historical holds and implementation |

[WI-101](WI-20261220-ATS-101-evidence-pack.md) supplied the earlier page and API table. [WI-107](WI-20261220-ATS-107-evidence-pack.md#evidence-pointers) records integrated controls and the explicit preservation of existing channel reprocessing. [WI-135](WI-20261220-ATS-135-evidence-pack.md#reproduction) and [WI-139](WI-20261220-ATS-139-evidence-pack.md) supersede older package fingerprints. The November 21 entry in docs/index.md describes an earlier pilot.

## Evidence pointers

Only this report and the linked summary were added by this WI. Observed on local Windows, main `93a907c9adf8717fa0069bf7ed4865b1f6ad8fbf` with existing tracked and untracked changes. The table describes the source before successor work. The package comparison below is a separate observation at 15:17 KST. A later edit or build needs fresh comparison.

### Release boundaries

- [Inventory](../../scripts/deployment/sales_release.py#L41) scans the sales controllers, with the five named non-sales controllers excluded. [Policy](../../scripts/deployment/sales_integrated.py#L32) separately records maintenance and listening-only holds. These are outside the 171. [Integrated nginx](../../scripts/deployment/sales_integrated.py#L81) generates 125 allowed pairs. Journey has 129 and pricing 132. Pricing adds member price decisions, renewal cancellation and reactivation to journey.
- [Vite](../../frontend/vite.config.ts#L192) selects the pricing manifest in [the storefront](../../frontend/src/config/storefront.ts#L6). [Axios](../../frontend/src/api/client.ts#L76), [pricing relay](../../scripts/validation/sales_storefront_relay.py#L39) and [application](../../src/salesRelease/java/com/atstudio/atstudio/config/RestrictedSales.java#L335) all check the release boundary. [IntegratedRoutes](../../src/salesRelease/java/com/atstudio/atstudio/config/IntegratedRoutes.java#L63) checks the pinned resource and the resolved method, mapping and concrete URI. Further [fixture admission](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesJourney.java#L358) restricts the designated synthetic buyer, paid period and synthetic track. Manifest inclusion alone does not prove a working business action.
- [PC router](../../frontend/src/salesRelease/pcRouter.tsx#L7) exposes seven named pages. [PC edge](../../scripts/validation/sales_pc/edge.py#L19) accepts 12 API pairs including bootstrap, verification and order lookup. [PC client](../../frontend/src/salesRelease/pcTest.ts#L42) bootstraps separately before five POST and six GET patterns. [SalesPcAccess](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesPcAccess.java#L48) also lists logout, absent from this edge and client. The [owner check](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesPcAccess.java#L168) limits account use. This trial has no administrator, marketing, original download or plan-management surface. Keep the trial unchanged. No assumption about NHN activation.
- [Selling router](../../frontend/src/router/index.tsx#L165) has 37 non-admin and 21 admin paths. This count of 37 pages is independent of the count of API holds. The read-only preview uses the same router with a stricter [request policy](../../frontend/src/api/client.ts#L136) and [server policy](../../src/salesCandidate/java/com/atstudio/atstudio/config/SalesCandidate.java#L166).
- The two excluded operations are B2-only trial consent (`POST /api/users/me/trial-consent`) and direct withdrawal (`DELETE /api/users/me`). [Profile](../../frontend/src/pages/subscriber/ProfilePage.tsx#L545) offers separate [private intake](../../frontend/src/pages/subscriber/PricingWithdrawal.tsx#L65) for a qualified pricing member. Intake performs no immediate deletion, refund or renewal cancellation.

### Ranked corrections for isolated TEST work

1. **Read-only preview controls.** [Admin routes](../../frontend/src/router/index.tsx#L274) mount normal pages for an ADMIN. Several guards below check only `isIntegratedSales()`. In `sales-candidate`, a control such as role change, site-setting save or new upload can be offered despite the preview rejecting its write. Keep read views where available, suppress unsupported actions including direct form submission, test deep links, and preserve the richer integrated mode. [Existing preview tests](../../frontend/src/test/salesCandidate.test.tsx#L30) exercise callbacks and request rejection. Add page-level checks. This is a static finding about controls, with no observed mutation.
2. **Plan and checkout descriptions.** [Plan cards](../../frontend/src/pages/public/SubscriptionPlanPage.tsx#L60), [comparison](../../frontend/src/pages/public/SubscriptionPlanPage.tsx#L320) and [FAQ](../../frontend/src/pages/public/SubscriptionPlanPage.tsx#L572) combine channel limits, cancellation at any time and ordinary business certification or plan-change explanations. [Quote details](../../frontend/src/pages/subscriber/SubscriptionPaymentPage.tsx#L1074) also show a channel quota. State which are illustrative limits. In pricing, distinguish enabled synthetic renewal controls from deferred switching, refunds, channel submission and business applications. Preserve the quoted amounts and terms, B2, general mode and the separate PC build.
3. **Channel lifecycle wording.** [The member page](../../frontend/src/pages/subscriber/WhitelistChannelPage.tsx#L389) holds new registration. [Existing edit and removal dialogs](../../frontend/src/pages/subscriber/WhitelistChannelPage.tsx#L564) can describe external processing even when only a CSV exists. [Entity](../../src/main/java/com/atstudio/atstudio/entity/WhitelistChannel.java#L70) and [service](../../src/main/java/com/atstudio/atstudio/service/WhitelistChannelService.java#L92) preserve existing reprocessing after an edit of EXPORTED, REGISTERED or REVISION_REQUESTED. Deletion of EXPORTED or REGISTERED requests removal. WI-107 deliberately retained these transitions. Preserve them, distinguish new requests from internal reprocessing in the text and test synthetic histories. No evidence these histories occurred during the PC trial. CSV creation proves no external handoff.
4. **Separate future product decision.** [Billing cancellation](../../src/main/java/com/atstudio/atstudio/service/BillingAgreementApplicationService.java#L385) can involve provider key deletion. The current [billing client](../../frontend/src/api/payments.ts#L143) only reads the agreement at this URI. No standalone DELETE call was found in the active SPA. Retain the hold. A future design must reconcile cleanup status and unsettled transactions independently of [renewal controls](../../frontend/src/pages/subscriber/PricingRenewal.tsx).

### All 37 held operations

All rows are held, including for the ordinary role shown. The role abbreviations follow [SecurityConfig](../../src/main/java/com/atstudio/atstudio/config/SecurityConfig.java#L60), method annotations and the business checks. **A** means ADMIN (24), **P** public entry (5), **M** authenticated self (4), **U** USER excluding ADMIN (2), **B** business U (2). Public reset and unsubscribe still require the relevant proof. M does not imply a USER-only matcher. A controller route does not guarantee service eligibility.

Controller references use `src/main/java/com/atstudio/atstudio/controller/<name>Controller.java`. UI names refer to `frontend/src/pages/{admin,auth,subscriber,creator}/<name>.tsx` unless prefixed with another folder. The last column names the reason for preserving the hold or the prerequisite for a separate synthetic test. No row represents a new request to an application.

#### Payments and entitlements · 16

| Method and route | Role | Controller | Pricing UI evidence | Hold reason or next isolated test |
|---|---|---|---|---|
| `DELETE /api/payments/billing-agreements/me` | U | Payment:110 | `api/payments.ts:145` reads only | Key cleanup, unresolved commands and provider result |
| `PUT /api/user-subscriptions/me` | M | UserSubscription:46 | SubscriptionManagePage:1011 | Separate charged upgrades from planned changes. Confirm actor policy before any release |
| `POST /api/admin/subscriptions/{planId}/price-changes` | A | SubscriptionPricing:28 | admin/SubscriptionManagePage:49 | Version, notification and renewal amount. Member decisions use a different path |
| `POST /api/admin/payments/refunds` | A | AdminPayment:203 | PaymentOperationsPage:2052 | Usage and remaining amount. Annual preview remains separate |
| `POST /api/admin/payments/refunds/{refundId}/approve` | A | AdminPayment:211 | PaymentOperationsPage:2730 | Operator identity and current eligibility |
| `POST /api/admin/payments/refunds/{refundId}/execute` | A | AdminPayment:220 | PaymentOperationsPage:2743 | One refund attempt, pending outcome and receipt |
| `POST /api/admin/payments/entitlement-corrections` | A | AdminPayment:251 | PaymentOperationsPage:2229 | Link payment and evidence of rights. Preview remains available |
| `POST /api/admin/payments/entitlement-corrections/{correctionId}/approve` | A | AdminPayment:259 | PaymentOperationsPage:2888 | Check current rights and duplicate approval |
| `POST /api/admin/payments/entitlement-corrections/{correctionId}/execute` | A | AdminPayment:271 | PaymentOperationsPage:2901 | Apply once and preserve prior license history |
| `POST /api/admin/user-subscription-corrections` | A | AdminUserSubscriptionCorrection:63 | UserSubscriptionCorrectionModal:1160 | Owner, reason, open request and grant period |
| `POST /api/admin/user-subscription-corrections/{correctionId}/approve` | A | AdminUserSubscriptionCorrection:70 | UserSubscriptionCorrectionModal:1067–1099 | Recheck actor and pending version |
| `POST /api/admin/user-subscription-corrections/{correctionId}/execute` | A | AdminUserSubscriptionCorrection:81 | UserSubscriptionCorrectionModal:1067–1099 | Stale period, grant reconciliation and trace |
| `POST /api/admin/payments/settlements/import` | A | AdminPayment:126 | PaymentOperationsPage:1914 | Synthetic statement only, duplicate batch recovery |
| `POST /api/admin/payments/settlements/reconcile` | A | AdminPayment:163 | PaymentOperationsPage:1932 | Test missing entries without real statements |
| `PUT /api/admin/payments/settlements/{settlementId}/ignore` | A | AdminPayment:173 | PaymentOperationsPage:2608 | Review exclusion and record reason |
| `PUT /api/admin/payments/reconciliation-incidents/{incidentId}/status` | A | AdminPayment:298 | PaymentOperationsPage:3026 | Separate investigation state from the payment outcome |

#### Identity and messaging · 8

| Method and route | Role | Controller | Pricing UI evidence | Hold reason or next isolated test |
|---|---|---|---|---|
| `POST /api/auth/resend-verification` | P | Auth:67 | EmailVerifyPage:66,153,177 | Restricted delivery and retry budget. Original verification remains separate |
| `POST /api/auth/forgot-password` | P | Auth:73 | LoginPage:124 | Recipient, consistent response and recovery after a failed submission |
| `POST /api/auth/reset-password` | P | Auth:84 | `router/index.tsx:195` | Pair with the approved recovery flow and test expiry and session invalidation |
| `POST /api/auth/social/{provider}` | P | Auth:33 | LoginPage:117, `router/index.tsx:196` | Provider callbacks, consent and eligibility need a decision |
| `PUT /api/users/me/marketing` | U | Campaign:50 | ProfilePage:542, `router/index.tsx:185` | Optional preference and version before any audience selection |
| `POST /api/marketing/unsubscribe` | P | Campaign:58 | `router/index.tsx:181` | Verify scoped token and opt-out before any campaign |
| `POST /api/admin/mail-campaigns` | A | Campaign:24 | MailCampaignsPage:201,264 | Approval of template and audience. Preview remains separate |
| `POST /api/admin/mail-campaigns/{id}/publish` | A | Campaign:40 | MailCampaignsPage:201,405 | Recheck exclusions, dispatch scope, cost and duplicate delivery |

#### Account and settings · 4

| Method and route | Role | Controller | Pricing UI evidence | Hold reason or next isolated test |
|---|---|---|---|---|
| `PUT /api/users/me/password` | M | User:68 | ProfilePage:115,445 | Current password and post-change session handling |
| `PUT /api/users/me/complete-profile` | M | User:76 | `router/index.tsx:199` | Requires approved social onboarding |
| `PUT /api/users/{userId}` | A | User:103 | UserManagePage:44,296 | Role changes affect existing sessions and administrator coverage |
| `PUT /api/admin/settings/{key}` | A | AdminSetting:19 | SiteSettingsPage:37,97,105 | Review permitted settings and protect reserved values |

#### Business certification · 3

| Method and route | Role | Controller | Pricing UI evidence | Hold reason or next isolated test |
|---|---|---|---|---|
| `POST /api/company-certifications` | B | CompanyCertification:35 | `router/index.tsx:240` | Business applicant and private document handling |
| `POST /api/company-certifications/me/documents` | B | CompanyCertification:49 | CompanyCertStatusPage:220 | Ownership, revision state and cleanup of replaced documents |
| `PUT /api/company-certifications/{certificationId}` | A | CompanyCertification:128 | CompanyCertManagePage:474 | Synthetic review and eligibility at both preparation and confirmation |

[CompanyCertificationService](../../src/main/java/com/atstudio/atstudio/service/CompanyCertificationService.java#L77) checks business type at application and resubmission. No business buyer participates in the first trial.

#### Track processing · 3

| Method and route | Role | Controller | Pricing UI evidence | Hold reason or next isolated test |
|---|---|---|---|---|
| `POST /api/tracks` | A | Track:34 | creator/TrackUploadPage:135,246,631 | Worker isolation and recording review. Track metadata updates are separate |
| `POST /api/tracks/admin/{trackId}/audio-processing/retry` | A | Track:104 | `components/track/AudioProcessingStatus.tsx:83,176` | Check the generation and single worker before allowing retries |
| `DELETE /api/tracks/{trackId}` | A | Track:207 | TrackManagePage:187,453 | Verify linked grants, media references and rollback first |

#### Whitelist registration and export · 3

| Method and route | Role | Controller | Pricing UI evidence | Hold reason or next isolated test |
|---|---|---|---|---|
| `POST /api/whitelist-channels/{channelId}/request` | M | WhitelistChannel:66 | WhitelistChannelPage:273,390,520 | Paid owner, frozen quota and duplicate request. Existing edits discussed above |
| `PUT /api/admin/whitelist-channels/{channelId}/status` | A | AdminWhitelistChannel:48 | WhitelistChannelManagePage:480,498,523 | Verify transition and distinguish internal records from external confirmation |
| `POST /api/admin/whitelist-channels/export` | A | AdminWhitelistChannel:63 | WhitelistChannelManagePage:308,318 | Recipient and selected fields need approval. Existing batch retrieval is separate |

## Commands and outputs

From repository root in PowerShell, `git branch --show-current`, `git rev-parse HEAD` and `git status --short` identified the local source. Read-only inspection used `rg -n` and `Get-Content -Encoding UTF8`. Initial lookups for a track upload page under admin and PC files named relay.py or operator.py missed. The actual paths were `pages/creator/TrackUploadPage.tsx`, `sales_pc/edge.py` and `sales_pc/pc_operator.py`. A shell brace-list search failed to parse in PowerShell and was repeated with explicit directories. These were discovery errors only.

### Inventory reproduction

Run the following Python from the repository root with `python -B -`. This reproduces the set checks and additionally checks this report's rows. The controller mapping scan checks the 37 against the current main source. The release inventory independently pins the full controller set.

~~~python
from pathlib import Path
from collections import Counter
import re, sys, os
sys.path[:0]=['scripts/deployment','scripts/validation']
import sales_integrated as i
os.environ['ATS_STOREFRONT_PRICING']='18'
import sales_storefront_relay as relay
from sales_pc import edge
src=Path("src")
tree='main/java/com/atstudio/atstudio/controller'
def read(p):
 return Path(p).read_text(encoding='utf8')
X=set(i.base.inventory())
pin=read(relay.MANIFEST)
P=set(pin.splitlines())
J=set(read(i.ROUTES.with_name('journey-routes.txt')).splitlines())
I=set(read(i.ROUTES).splitlines())
assert len(P)==len(pin.splitlines()) and I<J<P<X
E={'POST /api/users/me/trial-consent','DELETE /api/users/me'}
H=X-P-E
print('full, integrated, journey, pricing, excluded, review:',*(len(k) for k in (X,I,J,P,E,H)))
print(Counter(i.policy(i.ROUTES.read_bytes())[r] for r in H))
print(Counter(r.split()[0] for r in H))
before=re.findall(r'^\| \x60((?:POST|PUT|DELETE) /api/[^\x60]+)\x60 \|',read('deliverables/agent/WI-20261220-ATS-123-evidence-pack.md'),re.M)
assert set(before)==H|E and len(before)==len(set(before))
assert not any(relay.routes().fullmatch(re.sub(r'\{\w+\}','1',r)) for r in H|E)
pc={'POST '+p for p in edge.POST}|{'GET '+p.split('?')[0] for p in edge.GET}|{'GET /api/auth/verify-email','GET /api/payments/orders/{orderID}/outcome'}
assert pc<P and not (pc&H)
print('PC',len(pc))
s=read('frontend/src/router/index.tsx').split('const sellingRoutes')[1].split('function pilotUser')[0]
paths={p if p.startswith('/') else '/admin/'+p for p in re.findall(r"path: '([^']+)'",s) if p!='*'}
assert set(i.PAGES)==paths
print('pages',len(paths),'admin',sum(p.startswith('/admin') for p in paths))
controller={}
for p in (src/tree).rglob('*Controller.java'):
 s=read(p)
 prefix=re.search(r'@RequestMapping\("([^"]+)"\)',s)
 for m in re.finditer(r'@(Get|Post|Delete|Put|Patch)Mapping(?:\((?:\s*value\s*=\s*)?"([^"]+)")?',s):
  r=m[1].upper()+' '+(prefix[1] if prefix else '')+(m[2] or '')
  if r in H:
   assert r not in controller
   controller[r]=p.stem+':'+str(s.count('\n',0,m.start())+1)
assert set(controller)==H
report=read('deliverables/agent/WI-20261223-ATS-001-evidence-pack.md')
rows=re.findall(r'^\| \x60((?:POST|PUT|DELETE) /api/[^\x60]+)\x60 \| ([APMUB]) \| ([a-zA-Z]+:\d+) \|',report,re.M)
assert len(rows)==37 and {r for r,_,_ in rows}==H
assert all(controller[r].replace('Controller:',':')==c for r,_,c in rows)
print(Counter(role for _,role,_ in rows))
~~~

The static result was 25 POST, 10 PUT and 2 DELETE across six groups. No representative held path matched the pricing relay. The PC edge subset also excludes all 37. Every controller and role count is represented in the table. The template checks are separate from role-specific requests through a live server.

### Tests and package identity

~~~powershell
$env:ATS_STOREFRONT_PRICING='18'
python -B scripts/validation/sales_pair_check.py --jar-sha256 6b8968b1b30ceab3e9501d18f397dbced2ff259a6967a0377d5b761310a36c0a --web-sha256 1e336bf37d0109a696cbf816e0d4ed5fdf9e3711da24a838c797bc60130b016f --sql-sha256 a3e48d573c644e85534ac56cab55f37a1828de65f5a18f6e01a1b98c2fb49c11 --manifest-sha256 c7c4e08b1550de854ae2626cd8b886252971ea6be6f68468098c1c45ef0e7f3e
if ($LASTEXITCODE) { exit 1 }
$pc = python -I -B scripts/validation/sales_pc/pc_operator.py --fingerprint
if ($LASTEXITCODE) { exit 1 }
if ($pc -cne (Get-Content -Encoding ASCII -Raw scripts/validation/sales_pc/reviewed.sha256).Trim()) { throw "PC fingerprint changed" }
~~~

- PASS for [pricing pair comparison](../../scripts/validation/sales_pair_check.py#L60), `ats-local-18-20261220` with 803 class files, 155 served assets and the four WI-135 digests above. Unpinned discovery and the pinned check agreed.
- PASS for [PC input fingerprint](../../scripts/validation/sales_pc/pc_operator.py#L62) `5f2a319806a68e6a48379bd5a12acf18d968ab49ecc29247d90d9ab4da01c57d`, matching WI-139. PC archive SHA-256 `b35f382bb6c80d701e4d940a58000717f529a48ce1a533fae5f401437ddcbdaa`.
- No fresh compilation, startup, browser session, request, database access, real-data inspection, private trial-state check, email, payment, deployment or backup operation. The files on disk matched the earlier reviewed inputs. This does not establish that a new build from the evolving worktree would match them.

## Risks, rollback and follow-ups

Keep all 37 holds and the two exclusions. Assign the UI corrections to se with separate qa-fe checks for the preview, integrated mode, pricing and unchanged ordinary and B2 behavior. Include a regression covering all 37 method and path pairs at the release guards. Keep the PC review receipt tied to its exact inputs. A changed package requires independent review. A live commercial launch, personal records, provider registration, messages, migration, original delivery and backup settings remain outside this WI. Supersede only these two reports to retract this audit. There is no runtime rollback.
