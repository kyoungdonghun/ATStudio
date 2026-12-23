# Evidence Pack: WI-20261220-ATS-122

## Summary and scope

QA, REQ-20261220-ATS-031, 2026-12-20 KST. Offline candidate regression for original steps 14 and 15 after WI113. Local Windows main 207627434fa350a8908f9d4eb02d1115a9ce9496 with working changes. No release build or deployment.

## Reference Documents (Tier 0-2)

[Handoff](WI-20261220-ATS-122-handoff.md), QA injection per .claude/config/context-injection-rules.json.

- Tier 0, docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md for scope and reporting.
- Tier 1, docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md for isolation and checks.
- Tier 2, docs/index.md, docs/templates/eval-report-template.md and .agents/skills/react-best-practices/AGENTS.md for context. No frontend evaluation.
- [WI097](WI-20261220-ATS-097-evidence-pack.md) and [WI100](WI-20261220-ATS-100-evidence-pack.md) for the candidate cohort, [WI110](WI-20261220-ATS-110-evidence-pack.md) and [WI113](WI-20261220-ATS-113-evidence-pack.md) for reset behavior.

## Evidence and change

- [TossBillingProviderTest](../../src/test/java/com/atstudio/atstudio/service/payment/provider/recurring/TossBillingProviderTest.java#L768) previously started 17 synthetic HTTP servers on wildcard ephemeral addresses and called localhost. Before execution, changed those starts to a shared helper binding 127.0.0.1 and pointed baseUrl at that same IP. Test assertions and application code unchanged. Scoped git diff --check passed with a line-ending warning.
- [SalesCandidateJourneyIntegrationTest](../../src/test/java/com/atstudio/atstudio/security/SalesCandidateJourneyIntegrationTest.java#L53) uses MockMvc, H2, temporary synthetic audio and simulated Toss, mail and relay beans. Lines 126–280 check signup consent, verification, duplicate confirmation with one charge and one receipt, plan price decisions, cross-user denial, cancellation through the paid term and license persistence after simulated expiry. This journey uses a synthetic monthly purchase. It does not demonstrate resumption or a live renewal.
- build.gradle lines 157–165 select candidate sources. The separate release branch starts at line 196.

## Commands and tests

    .\gradlew.bat --offline -PsalesCandidate=true --max-workers=2 test --tests '*SalesCandidateTest' --tests '*SalesBillingNoticeTest' --tests '*SalesLicenseEvidenceTest' --tests '*SalesOrderEvidenceIntegrationTest' --tests '*SalesRefundMathTest' --tests '*SalesRefundTest' --tests '*SalesChargeVerificationTest' --tests '*SalesRefundVerificationTest' --tests '*RecurringRenewalCommandIntegrationTest' --tests '*RecurringRenewalServiceTest' --tests '*TossBillingProviderTest' --tests '*PaymentCommandTransactionFenceTest' --tests '*BillingMailOutboxIntegrationTest' --tests '*BillingAgreementApplicationServiceTest' --tests '*DownloadServiceTest' --tests '*LicenseServiceTest' --tests '*PasswordResetConsumptionIntegrationTest' --tests '*EmailServiceTest' --tests '*SalesCandidateJourneyIntegrationTest' --console=plain

BUILD SUCCESSFUL in 1m 37s. JUnit XML under build/test-results/test/TEST-*.xml. Suite starts 13:56:20.375–13:57:17.969 UTC. Python ElementTree summed root tests, failures, errors and skipped and separately counted testcase elements and distinct (classname, name) pairs.

| Cohort | Classes | Passed | Failed / error / skipped |
|---|---:|---:|---|
| WI097 candidate including loopback provider tests | 16 | 349 | 0 / 0 / 0 |
| WI113 EmailServiceTest and PasswordResetConsumptionIntegrationTest | 2 | 18 + 7 | 0 / 0 / 0 |
| SalesCandidateJourneyIntegrationTest | 1 | 1 | 0 / 0 / 0 |
| Single run | 19 | 375 | 0 / 0 / 0 |

370 unique class/display-name pairs. Three repeated blank inputs across two distinct fallback methods (EmailServiceTest.java lines 302 and 373) and two billing cycles across two renewal methods (SalesOrderEvidenceIntegrationTest.java lines 578 and 1286) explain all five collisions. Do not add earlier counts or claim 375 independent features. Compiler emitted deprecation and unchecked-use notes.

## Risks, rollback and follow-up

- No failed assertions in the selected scope. No evidence here of real receipt delivery, provider settlement, a browser flow, production database behavior or release readiness. Keep step 18 on hold.
- Candidate Gradle tasks share the parent build directory. WI117 was notified after completion to reconcile release compilation outputs. No explicit release task ran here.
- For rollback remove only this WI's reports and reverse the test helper, 17 calls and URL changes if required. Reverting would restore wildcard binding. No service or persistent data change.
- WI121 should reconcile with WI117 and independent release evidence.
