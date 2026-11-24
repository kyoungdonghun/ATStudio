# WI-20261124-ATS-012 · Live sales browser backend

Evidence owner: RE, 2026-11-24 KST. [Approved scope](../user/REQ-20261124-ATS-005.md) · [handoff and reference standards](WI-20261124-ATS-012-handoff.md) · [preceding service-level test](WI-20261124-ATS-011-evidence-pack.md).

## What runs

[SalesBrowserFixtureTest](../../src/test/java/com/atstudio/atstudio/security/SalesBrowserFixtureTest.java) binds the selling Spring Boot application to IPv4 loopback port 19412, with an in-memory H2 schema, synthetic MP3, individual monthly plan and private temporary storage. It replaces NCP, SMTP and Toss transports inside the test context. The public origin for the local UI, verification link and checkout callback is http://127.0.0.1:19413. No test control is exposed over HTTP.

Two separate browsers can complete signup and verify through a per-account local mailbox. After the user cancels the subscription using the normal application, the fixture moves that account's two synthetic dates into the past, then invokes the application renewal and expiration services. The completion check queries payment orders, subscription payments, licenses, track downloads, consents and expired subscription status for each account independently. It checks the combined charge count and that SMTP was never called.

## Reproduction

Start from the repository root with an empty `build/WI-20261124-ATS-012/run` directory. Preserve any earlier sanitized receipt separately before a fresh run. Write this line to `build/WI-20261124-ATS-012/isolated.gradle`:

```groovy
allprojects { layout.buildDirectory.set(file('build/WI-20261124-ATS-012/gradle')) }
```

```powershell
$env:ATSTUDIO_BROWSER_FIXTURE = 'local-only'
.\gradlew.bat --offline --console=plain -I build/WI-20261124-ATS-012/isolated.gradle test --tests '*SalesBrowserFixtureTest'
```

Wait for `ready.json` (seeded IDs and SHA-256). WI013 and WI014 exercise the local proxy and browser. Use synthetic accounts `desktop@example.invalid` and `mobile@example.invalid`; open each local mailbox link in its respective browser. Request expiry with `expire-desktop` and `expire-mobile` files only after the paid-through download on that device succeeds. Wait for the respective `expired-*` marker, exercise the expired member UI, and ask the fixture to exit with a `stop` file. The test checks both accounts again before generating `receipt.json`. Local mailbox files are temporary and must not be shared.

This covers local test doubles, a generated H2 schema and synthetic entitlement dates. Actual provider mail delivery, hosted card registration, payment, MySQL compatibility and scheduled jobs firing in production are outside this run. The fixture lives in the test source set. Its rollback consists of removing its test class and reports.

## Observed results

The first browser signup was rejected by Spring with HTTP 403 and `Invalid CORS request`. The proxy was rewriting the Host header. A direct empty signup with the original Host and Origin produced the expected HTTP 400 validation response. WI013 preserved the original Host in its local preview and the browser journeys continued with the same database. No production CORS settings were changed.

After WI014 reported completion on both devices, the per-account SQL assertions passed, including one order, one payment, one license, one download-history row and the expired subscription for each account. The fixture recorded two charges in total and zero additional charges. Gradle passed one test with zero failures, errors or skips in 248.472 seconds. Evidence under ignored `build/WI-20261124-ATS-012`: `run/receipt.json`, `fixture.log`, and `gradle/test-results/test/TEST-com.atstudio.atstudio.security.SalesBrowserFixtureTest.xml`. Both temporary mailbox files were removed. Hikari logged a clean shutdown, the test process exited with code 0, and TCP port 19412 had no listener.
