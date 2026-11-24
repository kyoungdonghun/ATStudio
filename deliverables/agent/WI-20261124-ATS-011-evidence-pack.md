# Sales candidate journey · WI-20261124-ATS-011

RE, 2026-11-24 KST. [Approved scope](../user/REQ-20261124-ATS-004.md) · [handoff](WI-20261124-ATS-011-handoff.md) · [user results](../user/WI-20261124-ATS-011-summary.md).

## Method

[SalesCandidateJourneyIntegrationTest](../../src/test/java/com/atstudio/atstudio/security/SalesCandidateJourneyIntegrationTest.java) starts a fresh Spring Boot sales-mode application context with MockMvc security filters, JWT, generated H2 schema, real JPA services, ephemeral local storage and a single test method. Documents, contact fields, track, price and credentials are synthetic. Billing and NCP transport are test doubles; SMTP is mocked and required to have no interactions. The billing-key encryption configuration uses the existing test resource. Background workers are disabled. No production settings, keys or traffic are used.

The member joins via POST /api/users, verifies via the token extracted from the outbound HTML, authenticates, prepares and confirms a monthly purchase using the application's own order/customer fields, obtains a file and license, cancels the subscription and receives the file again through its paid end date. The original paid-through date is checked at cancellation. Two isolated fixture dates are shifted at the last boundary to place the grant past expiration and the cancelled agreement past its next billing date. The renewal and expiry jobs are invoked through their local services. The final comparisons include the 403 file response, original license UUID, one payment ledger row, one order and a single provider charge with the expected order and amount.

## Reproduction and limits

Use an isolated Gradle init script with the following line, then execute from the repository root.

```groovy
allprojects { layout.buildDirectory.set(file('build/WI-20261124-ATS-011/gradle')) }
```

```powershell
.\gradlew.bat --offline -I build/WI-20261124-ATS-011/isolated.gradle test --tests '*SalesCandidateJourneyIntegrationTest' --console=plain
```

The first author invocation started before WI010 had produced the public policy contract and stopped on the missing policy path. The integrated rerun passed after WI010 supplied the scoped contract. The final candidate adds an exact prepared-order/amount check to the recorded provider charge. Latest Gradle log and JUnit XML are under build/WI-20261124-ATS-011 (ignored). This is one connected scenario. No browser rendering, routing through nginx, real provider delivery, live merchant authentication or calendar-time renewal was exercised. WI009 covers release-preparation input preflight separately. Rerunning this WI exercises the application, not those packaging checks.

The final candidate passed on 2026-11-24. Gradle completed in 1 minute 3 seconds. JUnit recorded one test in 26.394 seconds with zero failures, errors or skips.

Rollback of this WI consists of removing its test and two reports. Runtime files and operational state are unaffected.
