# Evidence Pack · WI-20261223-ATS-043

## Summary and scope

2026-12-23 KST · qa-integ · local Windows main, HEAD `2a37d8d59adde65b9ab0099c6b94745ad971eb1c`, shared dirty workspace. [Release recommendations per operation](../user/WI-20261223-ATS-043-summary.md) use the same row numbers. No release decisions were enacted.

- [x] Trace the 37 holds from ordinary controls to HTTP, controller, service and expected storage effects. Record policy and integration limits.
- [x] Check drift offline, preserve historical results, isolate component evidence from DB proof.

## Reference documents

[Handoff](WI-20261223-ATS-043-handoff.md) · `.claude/config/context-injection-rules.json` · qa-integ, cross-layer review, required tiers 0 and 1.

| Tier | Inputs and purpose |
|---|---|
| 0 | AGENTS.md and docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md for conventions |
| 1 | docs/policies/{security-policy,quality-gates}.md and docs/architecture/system-design.md for boundaries |
| 2 | docs/index.md current entry, docs/current-operations.md, REQ-20261223-ATS-006, REQ-20261220-ATS-031, WI032 summary and WI024–031 evidence from Dec 23, deploy/single-vps/runbooks/sales-readiness.md for closure limits. Frontend context from docs/standards/frontend-standards.md and .agents/skills/react-best-practices/AGENTS.md. |

## Evidence pointers

[Original inventory](../../scripts/validation/sales_held_operations.psv) supplies the role, operation, read control, entry screen and distinct historical service case for each row. [WI029](WI-20261223-ATS-029-evidence-pack.md) owns the 555 earlier passes including denial, duplicate and recovery cases. Its admission probe stopped before argument binding. [SalesHeldRoutesTest.java](../../src/salesReleaseTest/java/com/atstudio/atstudio/config/SalesHeldRoutesTest.java#L84) reads only the first four fields. [sales_held_check.py](../../scripts/validation/sales_held_check.py#L63) checks screen declarations. Neither proves a user can submit a form. A is admin, P public, M authenticated, U USER without ADMIN, B that USER with a business membership check.

### Ordinary source matrix

Trigger denotes the submission route. JSX references under `frontend/src` omit .tsx and give control/call lines. Binding is `api/*.ts` or inline client. Java locations are relative to `src/main/java/com/atstudio/atstudio/{controller,service}`. Each marker is a call inside the service method, sometimes a delegation. Effects describe intended storage paths under eligible inputs. Refusal or deduplication may produce no write. No row here establishes a browser-to-DB pass.

| # | Role | Operation | Trigger | Control/call | Binding | Controller | Service | Marker | Expected effect |
|---|---|---|---|---|---|---|---|---|---|
| 1 | U | DELETE /api/payments/billing-agreements/me | - | - | - | PaymentController:110 | BillingAgreementApplicationService.cancelMyBillingAgreement:385 | claimUserCancellation | Local stop + conditional key cleanup |
| 2 | M | PUT /api/user-subscriptions/me | /subscriptions/manage | pages/subscriber/SubscriptionManagePage:1555/825 | userSubscriptions:162 changeMySubscription | UserSubscriptionController:46 | UserSubscriptionService.changeSubscription:135 | planSubscriptionChange | Current/pending plan + cycle or charge command |
| 3 | A | POST /api/admin/subscriptions/{planId}/price-changes | /admin/subscriptions | pages/admin/PlanPriceAnnouncement:41/27 | pricingConsent:45 announcePrice | SubscriptionPricingController:28 | PricingConsentService.schedule:45 | saveAndFlush | Price revision + eligible capture |
| 4 | A | POST /api/admin/payments/refunds | /admin/payments | pages/admin/PaymentOperationsPage:2053/1032 | admin:901 createAdminPaymentRefund | AdminPaymentController:203 | AdminPaymentRefundService.createRefund:96 | reserve | Refund request + reservation + audit |
| 5 | A | POST /api/admin/payments/refunds/{refundId}/approve | /admin/payments | pages/admin/PaymentOperationsPage:2735/1062 | admin:912 approveAdminPaymentRefund | AdminPaymentController:211 | AdminPaymentRefundService.approveRefund:134 | approve | Refund approval + audit |
| 6 | A | POST /api/admin/payments/refunds/{refundId}/execute | /admin/payments | pages/admin/PaymentOperationsPage:2749/1207 | admin:923 executeAdminPaymentRefund | AdminPaymentController:220 | AdminPaymentRefundService.executeRefund:158 | executeRefundAt | Refund claim + outcome or pending |
| 7 | A | POST /api/admin/payments/entitlement-corrections | /admin/payments | pages/admin/PaymentOperationsPage:2231/1289 | admin:978 createAdminPaymentEntitlementCorrection | AdminPaymentController:251 | AdminPaymentEntitlementCorrectionService.createCorrection:126 | save | Correction request + snapshots + audit |
| 8 | A | POST /api/admin/payments/entitlement-corrections/{correctionId}/approve | /admin/payments | pages/admin/PaymentOperationsPage:2893/1313 | admin:989 approveAdminPaymentEntitlementCorrection | AdminPaymentController:259 | AdminPaymentEntitlementCorrectionService.approveCorrection:180 | approve | Correction approval + audit |
| 9 | A | POST /api/admin/payments/entitlement-corrections/{correctionId}/execute | /admin/payments | pages/admin/PaymentOperationsPage:2907/1465 | admin:1000 executeAdminPaymentEntitlementCorrection | AdminPaymentController:271 | AdminPaymentEntitlementCorrectionService.executeCorrection:203 | applyEntitlementCorrection | Correction + rights + optional local stop |
| 10 | A | POST /api/admin/user-subscription-corrections | /admin/user-subscriptions | pages/admin/UserSubscriptionCorrectionModal:1169/631 | userSubscriptions:253 createAdminSubscriptionCorrection | AdminUserSubscriptionCorrectionController:63 | AdminSubscriptionCorrectionService.requestCorrection:191 | save | Subscription correction + snapshots |
| 11 | A | POST /api/admin/user-subscription-corrections/{correctionId}/approve | /admin/user-subscriptions | pages/admin/UserSubscriptionCorrectionModal:1080/663 | userSubscriptions:267 approveAdminSubscriptionCorrection | AdminUserSubscriptionCorrectionController:70 | AdminSubscriptionCorrectionService.approveCorrection:251 | approve | Subscription approval + actor |
| 12 | A | POST /api/admin/user-subscription-corrections/{correctionId}/execute | /admin/user-subscriptions | pages/admin/UserSubscriptionCorrectionModal:1107/704 | userSubscriptions:281 executeAdminSubscriptionCorrection | AdminUserSubscriptionCorrectionController:81 | AdminSubscriptionCorrectionService.executeCorrection:277 | applyEntitlementCorrection | Subscription rights + optional local stop + audit |
| 13 | A | POST /api/admin/payments/settlements/import | /admin/payments | pages/admin/PaymentOperationsPage:1915/810 | admin:763 importAdminPaymentSettlements | AdminPaymentController:126 | AdminPaymentSettlementService.importSettlements:90 | claimAttempt | Import attempt + deduplicated settlements |
| 14 | A | POST /api/admin/payments/settlements/reconcile | /admin/payments | pages/admin/PaymentOperationsPage:1933/908 | admin:809 reconcileAdminPaymentSettlements | AdminPaymentController:163 | AdminPaymentSettlementService.reconcileMissingProviderSettlements:218 | persistMissing | Missing provider evidence |
| 15 | A | PUT /api/admin/payments/settlements/{settlementId}/ignore | /admin/payments | pages/admin/PaymentOperationsPage:2612/949 | admin:820 ignoreAdminPaymentSettlement | AdminPaymentController:173 | AdminPaymentSettlementService.ignoreSettlement:312 | ignore | Ignored status + note + audit |
| 16 | A | PUT /api/admin/payments/reconciliation-incidents/{incidentId}/status | /admin/payments | pages/admin/PaymentOperationsPage:3027/969 | admin:677 updateAdminPaymentReconciliationIncidentStatus | AdminPaymentController:298 | AdminPaymentIncidentService.updateIncidentStatus:40 | changeStatus | Incident status + audit |
| 17 | P | POST /api/auth/resend-verification | /email-verify | pages/auth/EmailVerifyPage:29/35 | auth:228 resendVerification | AuthController:67 | EmailService.resendVerification:102 | issueVerification | Verification token if eligible |
| 18 | P | POST /api/auth/forgot-password | /password-reset | pages/auth/PasswordResetPage:159/111 | auth:209 requestPasswordReset | AuthController:73 | EmailService.sendPasswordResetEmail:143 | save | Replace reset token if eligible |
| 19 | P | POST /api/auth/reset-password | /password-reset | pages/auth/PasswordResetPage:261/228 | auth:214 resetPassword | AuthController:84 | EmailService.resetPassword:204 | markUsed | Consume token + password + refresh clear |
| 20 | P | POST /api/auth/social/{provider} | /social-login/:provider | pages/auth/SocialLoginPage:32/66 | auth:192 socialLogin | AuthController:33 | auth/AuthService.socialLogin:88 | updateRefreshToken | Social user + refresh digest |
| 21 | U | PUT /api/users/me/marketing | /marketing/preferences | pages/subscriber/MarketingPreferencesPage:38/22 | mailCampaigns:60 setMarketing | CampaignController:50 | campaign/MarketingPreferenceService.change:34 | saveAndFlush | Consent version or withdrawal |
| 22 | P | POST /api/marketing/unsubscribe | /marketing/unsubscribe | pages/public/MarketingUnsubscribePage:41/22 | mailCampaigns:61 unsubscribe | CampaignController:58 | campaign/MarketingPreferenceService.unsubscribe:56 | withdraw | Link owner opt out |
| 23 | A | POST /api/admin/mail-campaigns | /admin/mail-campaigns | pages/admin/MailCampaignsPage:267/210 | mailCampaigns:54 createCampaign | CampaignController:24 | campaign/CampaignService.create:58 | saveAndFlush | Draft campaign |
| 24 | A | POST /api/admin/mail-campaigns/{id}/publish | /admin/mail-campaigns | pages/admin/MailCampaignsPage:407/213 | mailCampaigns:56 publishCampaign | CampaignController:40 | campaign/CampaignService.publish:91 | publish | Publication + conditional notice + due cohort |
| 25 | M | PUT /api/users/me/password | /profile | pages/subscriber/ProfilePage:834/404 | direct | UserController:68 | UserService.updatePassword:293 | updatePassword | Password + refresh clear |
| 26 | M | PUT /api/users/me/complete-profile | /complete-profile | pages/auth/SocialCompleteProfilePage:253/182 | direct | UserController:76 | UserService.completeProfile:268 | completeProfile | Profile fields + completion |
| 27 | A | PUT /api/users/{userId} | /admin/users | pages/admin/UserManagePage:516/227 | admin:87 updateUserAdmin | UserController:103 | UserService.updateUserByAdmin:335 | updateByAdmin | Role + audit + demotion refresh clear |
| 28 | A | PUT /api/admin/settings/{key} | /admin/settings | pages/admin/SiteSettingsPage:105/44 | settings:16 updateSetting | AdminSettingController:19 | SiteSettingService.setValue:44 | updateValue | Setting upsert |
| 29 | B | POST /api/company-certifications | /company-certification/apply | pages/subscriber/CompanyCertApplyPage:222/143 | companyCerts:33 applyCompanyCert | CompanyCertificationController:35 | CompanyCertificationService.apply:73 | save | Certification + document metadata + files |
| 30 | B | POST /api/company-certifications/me/documents | /company-certification/status | pages/subscriber/CompanyCertStatusPage:228/115 | companyCerts:47 resubmitCompanyCert | CompanyCertificationController:49 | CompanyCertificationService.resubmit:114 | clearDocuments | Replace documents + pending |
| 31 | A | PUT /api/company-certifications/{certificationId} | /admin/company-certifications | pages/admin/CompanyCertManagePage:569/283 | admin:134 processCompanyCert | CompanyCertificationController:128 | CompanyCertificationService.processReview:245 | process | Review state + audit |
| 32 | A | POST /api/tracks | /admin/tracks/upload | pages/creator/TrackUploadPage:344/301 | tracks:179 createTrack | TrackController:34 | TrackService.createTrack:88 | createTrackTransactional | Track + tags + audio storage |
| 33 | A | POST /api/tracks/admin/{trackId}/audio-processing/retry | /admin/track-manage | components/track/AudioProcessingStatus:183/103 | tracks:124 retryAudioProcessing | TrackController:104 | TrackService.retryAudioProcessing:490 | retryAudio | Audio processing requeue |
| 34 | A | DELETE /api/tracks/{trackId} | /admin/track-manage | pages/admin/TrackManagePage:516/224 | tracks:195 deleteTrack | TrackController:207 | TrackService.deleteTrack:416 | deactivate | Deactivate + unlink |
| 35 | M | POST /api/whitelist-channels/{channelId}/request | /whitelist-channels | pages/subscriber/WhitelistChannelPage:525/286 | whitelistChannels:41 requestWhitelistRegistration | WhitelistChannelController:66 | WhitelistChannelService.requestRegistration:121 | requestRegistration | Channel pending |
| 36 | A | PUT /api/admin/whitelist-channels/{channelId}/status | /admin/whitelist-channels | pages/admin/WhitelistChannelManagePage:521/199 | admin:201 updateAdminWhitelistChannelStatus | AdminWhitelistChannelController:48 | AdminWhitelistChannelService.updateStatus:113 | updateAdminStatus | Channel state + possible primary change |
| 37 | A | POST /api/admin/whitelist-channels/export | /admin/whitelist-channels | pages/admin/WhitelistChannelManagePage:316/232 | admin:226 exportAdminWhitelistChannels | AdminWhitelistChannelController:63 | AdminWhitelistChannelService.exportChannels:154 | markExported | Export batch + items + pending to exported |

### Reachability and integration boundaries

- The ordinary router at `frontend/src/router/index.tsx:144–316` mounts the pages. #3 is nested in admin SubscriptionManagePage:52, #10–12 in UserSubscriptionManagePage:213, #33 in TrackManagePage:380 and also TrackEditPage:337 and TrackUploadPage:439. #18 starts at LoginPage:409. PasswordResetPage:59–82 requires enabled capabilities and distinguishes request from token consumption. #20 runs on an OAuth return with matching state. #25–26 call Axios directly. #27 exposes role and reason only although the service accepts verification too. #28 binds COMPANY_CERT_GUIDE only. No broader UI is implied.
- Pricing and PC exclude all 37. See `api/client.ts:95–134` and WI029. Router candidateGate blocks #18–22, #26 and #29. Other ordinary controls are conditional or suppressed in sales mode. See subscriber SubscriptionManagePage:1011 (#2), admin SubscriptionManagePage:49 (#3), PaymentOperationsPage:751,1914–1933,2052,2229,2608,2730–2749,2888–2907,3026 (#4–9,13–16), UserSubscriptionCorrectionModal:1074–1169 (#10–12), EmailVerifyPage:155,179 (#17), MailCampaignsPage:201 (#23–24), ProfilePage:445 (#25), UserManagePage:44,216 (#27), SiteSettingsPage:37 (#28), CompanyCertStatusPage:227 and CompanyCertManagePage:477 (#30–31), TrackUploadPage:246, AudioProcessingStatus:176 and TrackManagePage:453 (#32–34), WhitelistChannelPage:273 and WhitelistChannelManagePage:318,523 (#35–37).
- #1 has only a read binding in api/payments.ts:144 and a PC path declaration. PricingRenewal:83 and subscriber SubscriptionManagePage:897 call api/userSubscriptions.ts:171, a different DELETE. UserSubscriptionService:266–306,349–366 stops renewal locally and allows eligible resumption. BillingAgreement.java:209 requires reusable key material. BillingAgreementCleanupTransactionService:70–117,143 and BillingAgreementApplicationService:385–408 instead claim cancellation and conditionally call provider deletion. Cleanup uncertainty requires reconciliation. This is a functional distinction. No evidence establishes the author's intent in omitting a separate button.
- #2 UserSubscriptionService:165–256 separates pending changes, zero difference and charge. #6 AdminPaymentRefundService:171–227 handles claims and uncertain provider outcomes. #9 and #12 apply local entitlement corrections. #24 CampaignService:91–121 fixes an audience when due. #34 TrackService:416–429 preserves issued license and download evidence. #37 AdminWhitelistChannelService:191–238 saves export snapshots and moves pending rows to exported. Operator confirmation of external registration remains separate.

## Commands and tests

1. `git status -sb` and `git rev-parse HEAD` established identity. Read-only source searches and source parsing compared all rows. A PowerShell brace glob failed, corrected with explicit paths. An exploratory field lookup reversed its dictionary and missed nested components. Corrected both before counting.
2. `python -B -X utf8 scripts/validation/sales_held_workflows.py` runs the original inventory first, then checks this table against source. Initial checker rejected #1 annotation indentation, #13 long wrapper and #24 concatenated URL. Fixed indentation handling, nearest exported function and campaign URL normalization. Final pass covered 171 relay checks, 132 pricing, 37 holds, 2 other exclusions, 12 PC routes, 58 page declarations, 36 calls and 37 service markers.
3. From frontend, pipe this module into `node --input-type=module` using installed dependencies. Vitest 4.1.4 passed 88/88 across two files at 19:22:55 KST in 12.69 s. Local jsdom and mocked APIs, including PasswordResetPage.test.tsx:97–105 and SubscriptionManagePage.test.tsx:1410–1443. No application env file loaded through Vite.

```js
import { startVitest } from 'vitest/node';
import react from '@vitejs/plugin-react';
import { resolve } from 'node:path';
const runner = await startVitest('test', ['src/pages/auth/PasswordResetPage.test.tsx', 'src/pages/subscriber/SubscriptionManagePage.test.tsx'], {
  config: false, watch: false, maxWorkers: 1, environment: 'jsdom', setupFiles: ['./src/test/setup.ts'], css: true,
}, { envDir: false, plugins: [react()], resolve: { alias: { '@': resolve('src') } } });
await runner?.close();
```

The first complete-document run also counted three reference tiers as matrix rows and failed length validation. Scoping the parser to the matrix heading fixed it. Six in-memory substitutions using `verify(rows, read(PACK).replace(old, new))` each raised SystemExit. The pairs were PasswordResetPage:159 → PasswordResetPage:11, requestPasswordReset → resetPassword, auth:209 → auth:214, AuthController:73 → AuthController:84, markUsed → markOther and the forgot-password trigger /password-reset → /login. The original evidence stayed intact.

## Risks and rollback

Source anchors are intentionally line-sensitive. They do not interpret every guard, validate payloads, detect arbitrary dynamically constructed URLs or verify a deployment. No backend suite rerun, live sender, provider, account or operational change. Preserve historical inventory and evidence. Remove only this pack, its paired summary and [new checker](../../scripts/validation/sales_held_workflows.py) together to roll back. WI048 independently reconciles WI044 runtime evidence.
