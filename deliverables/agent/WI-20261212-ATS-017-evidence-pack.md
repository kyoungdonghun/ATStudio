# WI-20261212-ATS-017 · Trial worker admission

2026-12-12 KST · se · working tree based on 0d2299e. [Handoff](WI-20261212-ATS-017-handoff.md) · [REQ](../user/REQ-20261212-ATS-002.md) · [summary](../user/WI-20261212-ATS-017-summary.md).

## Inputs and scope

Tier 0 core principles, documentation and development standards, glossary. Tier 1 security policy and quality gates. Tier 2 docs/index.md, WI010 matrix, WI011 B2TrialService, WI012 B2TrialWorkGate and erasure contract, WI004/008 evidence, active schema and service jobs.

- [x] B2TrialWorker coordinates the single-node barrier around transaction start through commit for local scheduled writes, and around each provider, billing or campaign handoff. It uses the server marker and checks current membership by ID. SubscriptionScheduler, PricingConsentService, RecurringRenewalService, RenewalNoticeScheduler, PaymentReconciliationService enforce active consent at the operation. Initial non-mutating candidate reads can still run while admission is closed. The existing non-B2 billing operations retain their original candidate, claim, transaction and ambiguity rules.
- [x] mail/BillingMailDispatcher, BillingMailOutbox, campaign/CampaignDispatcher, CampaignDelivery and CampaignAudience select the trial cohort before the 32-item page limit and recheck delivery eligibility. The additional tests put 35 other queued entries ahead of an eligible candidate. Operator-origin notices remain separately addressable. WithdrawalBillingCleanupCoordinator cannot re-run the B2 key cleanup after commit or on a timer. WI012 explicitly owns any safe direct cleanup. PaymentReconciliationIncidentService preserves the operator incident but does not queue a new email to report failed or unknown key deletion for a withdrawn B2 owner.
- [x] B2TrialWorkerTest and campaign/B2TrialCampaignTest include current, stale, missing, protected grant, closing and globally blocked users, a concurrent closure, a changed marketing recipient, and operator-incident regression in PaymentReconciliationIncidentServiceTest. H2 in-memory, mock sender/provider, local Spring slices only. The concurrency test synchronizes an in-flight handoff and exclusive closure using the real in-process gate.

## Reproduction and results

From the repository root, place `allprojects { layout.buildDirectory = file('build/WI-20261212-ATS-017/out') }` in the isolated local init script and run `gradlew.bat --offline --console=plain --max-workers=2 --project-cache-dir build/WI-20261212-ATS-017/cache -I build/WI-20261212-ATS-017/isolate.gradle -Pb2Test=true test` with separate --tests selectors for *SubscriptionSchedulerTest, *RecurringRenewalServiceTest, *PaymentReconciliationService*Test, *WithdrawalBillingCleanupCoordinatorTest, *RecurringRenewalCommandIntegrationTest, *BillingMailOutboxIntegrationTest, *MailCampaignIntegrationTest, *B2TrialCampaignTest, *B2TrialWorkerTest and *PaymentReconciliationIncidentServiceTest.

First run 62/76. A non-marker repository slice had no WI011 trial bean. WI011 restored ordinary slice compatibility and the affected 14 tests passed. Next 83/84. A campaign mock returned a different ID than its claimed row, fixed in the test double and confirmed in the focused two-case run. After WI015 improvements, 94/94 across 11 suites passed, zero skipped. The 94 include 6 worker, 2 campaign isolation, 10 incident, 8 campaign, 8 outbox, 23 reconciliation, 29 renewal, 6 expiration and 2 withdrawal coordinator cases. Local raw logs and XML under build/WI-20261212-ATS-017 remain outside the tracked evidence. B2-specific unit tests mock the marker, while WI014 uses its actual resource.

## Limits and rollback

This does not claim multi-node coordination, provider-side deletion, timer schedules on production, or approval to retry unclear external effects. Existing claimed provider outcomes still require reconciliation. Withhold the matched WI011/012/013/017 release as a unit on failure. Roll back only the named job changes and test additions in this local candidate. Do not rewind a trial exclusion ledger or replay prior mail or charges.
