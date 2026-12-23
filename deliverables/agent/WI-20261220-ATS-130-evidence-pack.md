# Evidence Pack · WI-20261220-ATS-130

## Summary and scope

Original ⑮. Implemented one authorized TEST order per invocation with scheduling off. Local Windows se verification on 2026-12-20 KST, main 207627434fa350a8908f9d4eb02d1115a9ce9496 plus concurrent work. No registration, launcher, endpoint, configuration, JAR build or deployment. [Summary](../user/WI-20261220-ATS-130-summary.md).

## Reference documents

[Handoff](WI-20261220-ATS-130-handoff.md), [REQ](../user/REQ-20261220-ATS-031.md), [WI123](WI-20261220-ATS-123-evidence-pack.md), [WI129 batch finding](WI-20261220-ATS-129-evidence-pack.md). MA injection per .claude/config/context-injection-rules.json, se [0].

- Tier 0 docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md for scope and code.
- Tier 1 docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md for authorization and isolation.
- Tier 2 docs/index.md, docs/templates/eval-report-template.md and .agents/skills/react-best-practices/AGENTS.md for decision context. No UI work.

## Evidence and changes

- [SalesTestReceipt](../../src/salesRelease/java/com/atstudio/atstudio/service/mail/SalesTestReceipt.java#L42) is present only in salesRelease sources and has no component annotation. Requires explicit background OFF and no scheduling processor, no outer transaction, no B2 marker, TEST-shaped Toss settings and caller-supplied member ID, billing order ID and single Gmail address. Body uses fixed TEST wording, amount, plan and validated order. No arbitrary queue text or payment identifiers beyond the order number.
- Lines 65–124 lock the unique pending fingerprint and associated proof in one transaction. Check verified, active individual user, exact mailbox and order, initial STANDARD monthly KRW 9,900 TOSS order and matching completed payment, one provider attempt, sales quote, consent, period, provider transaction, amount and approval time. The event key, email and fingerprint also receive exact Java comparisons. The sanitized provider approval is local evidence. It does not establish merchant identity or environment.
- [Outbox](../../src/main/java/com/atstudio/atstudio/service/mail/BillingMailOutbox.java#L75) shares the existing claim under the same transaction as verification. Ordinary polling retains REQUIRES_NEW. [Dispatcher](../../src/main/java/com/atstudio/atstudio/service/mail/BillingMailDispatcher.java#L51) shares MIME rendering, fingerprint header, authenticated relay and finish. Submission follows committed CLAIMED. An unconfirmed relay attempt becomes UNKNOWN. A crash after claim can leave CLAIMED. Neither is eligible for another dispatch. Ordinary batch selection and B2 formatting remain intact.
- [Integration test](../../src/salesReleaseTest/java/com/atstudio/atstudio/service/SalesTestReceiptIntegrationTest.java#L87) uses H2 in MySQL mode with the sales SQL resources, actual prepare, accept and confirm services, synthetic recurring provider, and mocked SMTP and relay. It imports the helper only in the test slice. Lines 136–170 assert three unrelated PENDING notices, one addressed TEST submission with committed CLAIMED, refusal on reentry and after ACCEPTED or UNKNOWN. Lines 171–196 reject wrong caller inputs, wrong mode, unverified account, amount, plan proof or missing approval with no claim or relay call.

## Reproduction and tests

Run in a disposable PowerShell process. Gradle redirects outputs after salesRelease applies its own layout. Only test tasks requested.

    $env:ATS_SALES_RELEASE_ID = 'ats-local-wi130-test'
    $tmp = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ('ats-wi130-' + [guid]::NewGuid().ToString('N')))
    $tmp.FullName
    $init = Join-Path $tmp 'isolated.gradle'
    Set-Content -Encoding ASCII -LiteralPath $init -Value ("afterProject { p -> p.layout.buildDirectory.set(new File('" + $tmp.FullName.Replace('\','/') + "/out')) }")
    .\gradlew.bat --offline --no-build-cache --no-configuration-cache --no-daemon --project-cache-dir (Join-Path $tmp 'cache') -I $init -PsalesRelease=true --max-workers=2 test --tests '*SalesTestReceiptIntegrationTest' --tests '*BillingMailOutboxIntegrationTest' --tests '*B2TrialWorkerTest' --console=plain

BUILD SUCCESSFUL in 1m 22s. XML under %TEMP%/ats-wi130-128a69c0681a4df78af421b8920f4e51/out/test-results/test. SalesTestReceiptIntegrationTest 3, BillingMailOutboxIntegrationTest 9 and B2TrialWorkerTest 6. Total 18 passed, zero failures, errors or skips. The nine outbox tests repeat WI129 after the refactor. Compiler reported deprecation and unchecked-use notes. Scoped git diff --check passed on shared mail files.

## Risks, rollback and follow-up

- WI133 should verify the trusted caller independently binds one authorized adult, one TEST merchant and order, one inbox, and the total run budget. A user ID and verified mailbox do not establish age. Key shape cannot prove provider environment. No caller or run-wide authorization ledger was introduced. Never call the batch dispatcher in a one-receipt run.
- The fixture mocks PaymentReceiptEvidenceService. A provider-hosted receipt URL, real payment, MySQL locking, real SMTP AUTH, relay policy, provider and inbox acceptance are unverified. Existing archives predate these edits. Preserve all unresolved claims and reconcile before any further action. Original ⑱ remains on hold.
- Roll back only the new helper, integration test and both WI130 reports and undo the two shared method extractions. No schema, configuration or persistent data rollback.
