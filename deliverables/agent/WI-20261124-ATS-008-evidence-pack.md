# WI-20261124-ATS-008 · Offline Toss sales candidate check

2026-11-24 KST. Approved local scope: [REQ](../user/REQ-20261124-ATS-003.md), [handoff](WI-20261124-ATS-008-handoff.md). Existing release examples and enforcement remain provider-disabled. The standalone checker reuses the bundle auditor's non-evaluating parser and exact callback definitions. It makes no HTTP, database or shell requests. Only the checker, its tests and this two-document record were added.

## Reproduce

Run from the repository root:

    python -m unittest discover -s scripts/deployment -p test_toss_sales_preflight.py -v
    .\gradlew.bat --offline --console=plain test --tests '*RecurringRenewalServiceTest' --tests '*PaymentRefundResilienceIntegrationTest' --tests '*AdminPaymentEntitlementCorrectionServiceTest' --tests '*BillingAgreementPrepareIdempotencyIntegrationTest' --tests '*BillingAgreementCancellationTransactionIntegrationTest' --tests '*BillingAgreementFailurePersistenceIntegrationTest'

The recorded Gradle run used --max-workers=2 and -I build/WI-20261124-ATS-008/isolated.gradle with layout.buildDirectory pointing at build/WI-20261124-ATS-008/gradle. Exit 0 in 67s. JUnit XML counts respectively 15, 14, 18, 20, 4, 4. All 75 passed with 0 skipped/errors/failures. The six Python tests passed. Existing deprecation and unchecked compile notices. No whole-suite or live acceptance claim.

## Operational interface

Use `python scripts/deployment/toss_sales_preflight.py [off|test|live]` with a pipe carrying the selected literal environment lines. No interactive entry or key arguments. Do not pass an entire secrets file. For a deterministic synthetic example in PowerShell:

    @'
    APP_BASE_URL=https://atmusic.co.kr
    TOSS_CLIENT_KEY=test_ck_synthetic
    TOSS_SECRET_KEY=test_sk_synthetic
    TOSS_BILLING_AUTH_SUCCESS_URL=https://atmusic.co.kr/subscriptions/checkout/success
    TOSS_BILLING_AUTH_FAIL_URL=https://atmusic.co.kr/subscriptions/checkout/fail
    '@ | python scripts/deployment/toss_sales_preflight.py test

All five fields above are required for active input. Include any overrides of TOSS_BILLING_ISSUE_URL, TOSS_BILLING_CHARGE_URL, TOSS_BILLING_DELETE_URL, TOSS_PAYMENT_LOOKUP_BY_ORDER_ID_URL and TOSS_CANCEL_URL from the candidate. Only canonical endpoints pass. For off, missing or empty client and secret fields pass. Exit 2 denotes HOLD. The example key strings are inert fixtures.

A pass describes only supplied field shape. No proof of effective Spring property precedence, runtime provider inactivity, membership of a particular MID, key validity, scheduler ownership or approved real money. Recheck these in the bounded release workflow and apply external egress controls for isolated trials. Rollback removes the standalone checker/tests and these records without touching production or payment data.
