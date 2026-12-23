# Evidence Pack · WI-20261220-ATS-005

## Summary

2026-12-20 00:22 KST, qa-integ, local Windows main 2076274 with working changes. Connected synthetic candidate orders to the database billing outbox. No production code changes.

## Scope / DoD Check

The candidate test slice enables billing event capture with dispatch disabled. Only the test process claims messages. The fixture requires an embedded H2 URL before performing fixture initialization.

## Reference Documents

[Tier 0–2 inputs and scope](WI-20261220-ATS-005-handoff.md), [request](../user/REQ-20261220-ATS-002.md), [notice rules](WI-20261220-ATS-003-evidence-pack.md).

## Evidence Pointers

In src/salesCandidateTest/java/com/atstudio/atstudio/service/SalesOrderEvidenceIntegrationTest.java, lines 30–53 bind the outbox and reminder service. Lines 342–350 check no receipt on missing approval. Lines 647–690 check that final failure or recovery suppresses stale retry instructions, the final stop retains the original expiry, and delayed renewal uses the actual approval day with its original end anchor. Lines 692–747 check one claim for repeated confirmation, cancellation during retry and repeated D−3 capture. The fixture moves the paid period to a synthetic renewal date, without waiting for a scheduler.

## Commands & Outputs

Run with local offline dependencies from the workspace root. The isolated run also provided an init script setting layout.buildDirectory to a fresh temporary directory and used a separate --project-cache-dir.

```powershell
.\gradlew.bat --offline --no-configuration-cache -PsalesCandidate=true --max-workers=2 test --tests "*SalesOrderEvidenceIntegrationTest" --tests "*BillingMailOutboxIntegrationTest" --tests "*SalesBillingNoticeTest" --tests "*PaymentRefundResilienceIntegrationTest" --console=plain
```

## Tests

The first 40 order tests passed. The final run included the earlier cases. JUnit XML under %TEMP%/ATS-20261220-wi005/out/test-results/test showed 41 order, 9 outbox, 9 notice and 15 refund tests, 74 passed without failures, errors or skips.

Separately the MA reported 34 passing JUnit tests across four suites for the default build via `python -B scripts/validation/feature-trial/test_billing_relay.py --journey`. A committed cancellation through authenticated loopback SMTP reached dry acceptance once after two dispatches. This is separate from the candidate H2 test.

## Risks / Rollback

No live provider, external mail, real card, scheduler or production verification. Roll back only the WI005 test imports, properties, outbox cleanup and assertions. Preserve preexisting candidate changes and all other work.
