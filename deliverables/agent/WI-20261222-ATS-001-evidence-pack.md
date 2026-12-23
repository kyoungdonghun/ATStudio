---
version: 1.0
last_updated: 2026-12-22
project: ATS
owner: qa-integ
category: evidence
status: reviewed
---

# WI-20261222-ATS-001 application mail dependency inventory

## Summary and scope

On 2026-12-22 KST, qa-integ reviewed the local main worktree at 2076274 including untracked sales sources. This inventory covers the Spring and React edges of [REQ 001](../user/REQ-20261222-ATS-001.md). WI002 owns relay packaging, production bindings, PC scripts, independent alerts and policy generation. WI003 owns the combined design. Local source alone cannot establish the running server version.

- [x] Identified provider-specific references, indirect dispatchers, modes, consumers and held paths.
- [x] Distinguished historical results from required migration tests. No live or synthetic execution.
- [x] Only this evidence and the [summary](../user/WI-20261222-ATS-001-summary.md) were authored in this WI.

## Injected context

The [handoff](WI-20261222-ATS-001-handoff.md) carries the ordered context from MA and `.claude/config/context-injection-rules.json` for qa-integ, integration review and documentation.

| Tier | Inputs | Purpose |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope, evidence and naming |
| 1 | docs/policies/{security-policy,quality-gates,access-control-policy}.md | Privacy, explicit handoffs and limits |
| 2 | docs/index.md, docs/templates/eval-report-template.md, docs/standards/frontend-standards.md, .agents/skills/react-best-practices/AGENTS.md | Current decisions and UI scope |

Later evidence takes precedence over the November entry. See [B2 allowance](../user/REQ-20261213-ATS-006.md#L56), [December 13 reset receipt · public summary](../../docs/registry/git-checkpoint-20261223.md#december-13-b2-restrictions), [sales recovery](../user/WI-20261220-ATS-110-summary.md), [PC review](WI-20261220-ATS-139-evidence-pack.md) and [sales restrictions](../user/REQ-20261220-ATS-031.md). Prior reset receipt did not exercise the link. The later PC test used simulated providers.

## Reproduction and direct references

Run from repo root with default ripgrep ignore rules. The first scan counted 18 files, including four untracked sales files. The second pass followed usage, including classes without a provider token. An unbounded substring such as ncp also matches adminRoleSyncPromise. No standalone SMS reference was found within these source roots.

```powershell
rg -li '\bncp\b|\bsens\b|NcpMailTransport|NCP_MAIL|\bncp[.:-]|ncp:mail:|sens\.apigw|네이버\s*클라우드|\bsms\b' src frontend/src
rg -n 'JavaMailSender|emailService\.|BillingNotices\.|BillingMailEvent|OperationalMailSender|AuthenticatedBillingRelay|deliveryMode|CampaignDispatcher|SalesTestReceipt' src frontend/src
git ls-files --others --exclude-standard -- src frontend/src
```

Java paths below are relative to `src/<source set>/java/com/atstudio/atstudio/`. The default set is main.

| Direct hits | Owners and disposition |
|---|---|
| 4 main | `src/main/resources/application.yml:27–38,126–140`, `service/mail/NcpMailTransport.java:31–115`, `service/EmailService.java:37–50,218–249`, `service/UtilService.java:61–68,99–109,267–281`. Only non-B2 EmailService can choose direct NCP. Retire this option on the new path, reject stale transport values and keep explicit SMTP validation. The NCP constructor currently rejects unknown transport names. The old 202/requestId/requestCount and substitution rules belong only to that adapter. Retain the class in any old sealed artifact still loaded reflectively until its consumer is replaced. |
| 3 sales, all untracked | salesCandidate `config/SalesCandidate.java:74–93`, salesRelease `config/RestrictedSales.java:181–201`, `config/SalesPcTest.java:154–163`. These references deny credentials. Keep denials for stale NCP inputs and extend to new provider material. App processes must not receive the provider key. |
| 1 web | `frontend/src/api/auth.ts:94,98` declares NCP_MAIL in two unions. Keep historical compatibility until old responses retire. App still reports REMOTE_SMTP through the relay. |
| 10 tests | salesCandidateTest `SalesCandidateTest` (untracked), test `B2TestReleaseTest`, `AuthTokenSecurityIntegrationTest`, `SalesBrowserFixtureTest`, `SalesCandidateJourneyIntegrationTest`, `EmailServiceTest`, `PasswordResetConsumptionIntegrationTest`, `VerificationRecoveryIntegrationTest`, `UtilServiceTest`, `NcpMailTransportTest`. Replace constructor mocks when retiring the direct path, keep mode rejection tests and provider-specific fixtures distinct. |

## Indirect execution and acceptance matrix

| Route | Source and disposition | Required regression |
|---|---|---|
| Mail boundaries | `config/B2TestRelease.java:29–36`, `config/SalesDomain.java:16–26`, `service/mail/AuthenticatedBillingRelay.java:19–57`, `build.gradle:59–62`. B2 requires external-delivery mode through authenticated loopback port 19125. Preserve the same-connection SMTP 235 check and deny direct external host configuration. | Refuse wrong peer, missing credentials, capture port and absent AUTH. Verify both the local acknowledgement and downstream provider outcome. |
| Account mail | `service/UserService.java:120`, `controller/AuthController.java:60–84`, `service/EmailService.java:62–158,190–249`. Registration and explicit resend share a verification body. Reset is separate. The sales marker enables signup rollback/503 and reset rollback with a neutral response. B2 is mutually exclusive with this marker. | Test expired, consumed and superseded links, 24 h verification, one-minute resend gate and 1 h reset. B2 can retain a new token after a failed delivery. Protect these writes during cutover. A lost acknowledgement can invalidate an emailed link in sales. Preserve owner and neutral reset responses, no automatic replay. |
| Billing and operator notices | `service/mail/BillingMailEvent.java:11–46`, `BillingMailOutbox.java:26–115`, `BillingMailDispatcher.java:26–90` in the same folder. At capture, fingerprint is unique and the business transaction owns insertion. Validate recipients and current eligibility at claim. Commit CLAIMED before sending and preserve the event header. | Preserve B2 member filtering, operator-only routing, suppression, duplicate protection and the two current-only reactivations for suppressed reminders and price requests. Do not replay CLAIMED, UNKNOWN or ACCEPTED. A receipt is provider acceptance, not delivery. Keep B2 trial text distinct. |
| Policy and marketing | `controller/CampaignController.java:24–59`, `service/campaign/{CampaignService.java:30–39,91–142,MailCampaign.java:16–18,74–76,CampaignDispatcher.java:11–26,CampaignDelivery.java:38–84,CampaignMailContent.java:9–41,MarketingPreferenceService.java:34–56}`, `service/mail/OperationalMailSender.java:10–35`. Both billing dispatch and campaign switches matter. The later `scripts/deployment/b2_release_check/policy_046.py:36` overrides the false runtime baseline, with a matching assertion in `test_launch_052.py:60`. | Respect the independent B2 advertising prohibition. Keep audience and consent checks at claim and delivery, expired notice suppression and opt-out links. Terms and adverse terms share a subject, with different deadlines. PRIVACY is a policy change, not proof of periodic usage disclosure. |
| Legacy notices | `service/RecurringRenewalService.java:291–314`, `PaymentReconciliationIncidentService.java:365–419`, `EmailService.java:160–188`. Billing-disabled alternatives send renewal failure or detailed incident mail. They lack the outbox envelope. | Keep disabled for this migration. Never route their detailed messages through a broad fallback or infer delivery from markNotified. |
| Sales isolation | salesRelease `config/SalesJourney.java:79–95` uses a synthetic SMTP listener. `config/SalesPcTest.java:71–84,95–127,172–202`, `SalesPcAccess.java:75,131–138,218–233`, `SalesPcOrders.java:21–36`, `service/SalesTestConfirmation.java:262–268`, `service/mail/SalesTestReceipt.java:47–67` scope real-capable acceptance to one designated signup and one approved TEST order. | Retain the one-shot verification marker, synchronous scoped receipt and usage date guards. No scheduled draining. Re-review changed artifacts and revise the December-specific zero-cost check before a separately authorized send. Reconcile both actual receipts and order state before cleanup. |
| UI | `dto/util/PublicCapabilitiesResponse.java:9–18`, `frontend/src/pages/auth/{LoginPage.tsx:125,SignupPage.tsx:173,PasswordResetPage.tsx:82}`, `salesRelease/pcTest.ts:68,113–114`, `pages/admin/MailCampaignsPage.tsx:32–34,262–265`, `router/index.tsx:180–185,308` under frontend/src. | Preserve LOCAL_SMTP development hints, REMOTE_SMTP in PC mode, disabled reset in the scoped trial, and separate admin acceptance, uncertainty and suppression states. Retain member preferences and unsubscribe routes. |

### Producer reconciliation

The following mapping uses `deploy/single-vps/restricted-mail/relay.py:41–62,226–237`. These stage numbers identify routing categories. A number alone does not establish authorization to send.

| Stage | Producer under service/ |
|---|---|
| 1, 3 | EmailService verification including resend, and password reset. Stage 2 belongs to the historical three-step sequence only. |
| 10 | PaymentCommandTransactionService:742,786,854,917. Initial, upgrade and renewal use the payment-success event. |
| 11 | UserSubscriptionService:310, AdminSubscriptionCorrectionService:328, AdminPaymentEntitlementCorrectionService:258, PricingConsentService:124. |
| 12 | RenewalNoticeScheduler:20–28 and RenewalNoticeService:55,123–131. |
| 13, 14 | PaymentCommandTransactionService:339,379,392,457,696 and SubscriptionScheduler:122,149. Retry, final stop and missing terms or price consent must retain distinct details. |
| 15, 16 | UserSubscriptionService:285 and BillingAgreementCleanupTransactionService:102 for cancellation. PaymentRefundTransactionService:228 for a confirmed refund. |
| 17, 18 | PaymentReconciliationIncidentService:365–378 for operator reconciliation. PricingConsentService:199,233 for change consent. |
| 19, 20, 21 | QuestionService:103–104,143,218 for member intake, response and operator alert. 17 and 21 are operator-only. |
| 22 | Independent backup warning in WI002, outside the 12 billing event kinds. |
| 23, 24, 25 | CampaignMailContent:9–19 for terms, privacy change and marketing. Keep 25 blocked in B2 even if a provider can accept it. |

## Verification, risks and rollback

No service action, tests, DNS check, credential read or message submission occurred. Future checks should extend AuthenticatedBillingRelayTest, BillingMailOutboxIntegrationTest, BillingMailRelayJourneyTest, MailCampaignIntegrationTest, B2TrialCampaignTest, SalesBillingDispatchScopeTest and SalesTestReceiptIntegrationTest alongside the direct-hit tests. Include a simulated post-acceptance timeout and a refusal before submission. Preserve both ledgers and isolate disputed entries. A configuration rollback must retain claims and never trigger a second charge. This WI is documentation only. Its two new files can be withdrawn together. Operational cutover and recovery criteria are assigned to WI003.
