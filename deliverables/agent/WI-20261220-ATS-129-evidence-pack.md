# Evidence Pack · WI-20261220-ATS-129

## Summary and scope

Original ⑮. Manual dispatch remains a batch operation when scheduling is off. The single-receipt external TEST condition fails even though all characterization tests pass. Local qa-integ, Windows, 2026-12-20 KST, main 207627434fa350a8908f9d4eb02d1115a9ce9496 with existing concurrent edits.

## Reference documents

[Handoff](WI-20261220-ATS-129-handoff.md), [REQ](../user/REQ-20261220-ATS-031.md), [WI122](WI-20261220-ATS-122-evidence-pack.md), [WI123](WI-20261220-ATS-123-evidence-pack.md). MA injection per .claude/config/context-injection-rules.json, qa-integ [0, 1].

- Tier 0 docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md for scope and evidence.
- Tier 1 docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md for isolation and authorization.
- Tier 2 docs/index.md, docs/templates/eval-report-template.md and .agents/skills/react-best-practices/AGENTS.md for decision context. No UI work.

## Evidence and patch

- Added [SalesBillingDispatchScopeTest](../../src/salesCandidateTest/java/com/atstudio/atstudio/service/mail/SalesBillingDispatchScopeTest.java#L36) and [summary](../user/WI-20261220-ATS-129-summary.md). Candidate classpath, H2 and real outbox events, transactions, scheduling guard and dispatcher. SMTP and authenticated relay mocked. No archive startup. Lines 58–60 check absence of scheduling post-processors. Lines 78–109 show four distinct attempts in ID order including the previous order for the same email, another user and an operator. The target simulated timeout stays UNKNOWN, the other three become ACCEPTED in the fixture. Re-record and another poll do not repeat any attempt. Lines 112–121 show one attempt with no competing notices.
- [WI122 journey](../../src/test/java/com/atstudio/atstudio/security/SalesCandidateJourneyIntegrationTest.java#L184) starts from an empty queue. [Candidate guard](../../src/salesCandidate/java/com/atstudio/atstudio/config/SalesCandidate.java#L81) prohibits billing dispatch. [RestrictedSales](../../src/salesRelease/java/com/atstudio/atstudio/config/RestrictedSales.java#L188) only permits the journey to record billing notices, with dispatch and external delivery disabled.
- [Dispatcher](../../src/main/java/com/atstudio/atstudio/service/mail/BillingMailDispatcher.java#L51) before WI130 takes up to 32 ordinary pending IDs ordered by ID. B2 filtering and disclaimer are separate. [Outbox](../../src/main/java/com/atstudio/atstudio/service/mail/BillingMailOutbox.java#L76) claims and finishes in separate transactions. [Relay](../../src/main/java/com/atstudio/atstudio/service/mail/AuthenticatedBillingRelay.java#L19) requires loopback, configured sender and SMTP AUTH reply 235. [SalesRelay](../../deploy/single-vps/restricted-mail/relay.py#L223) checks recipient policy, types, deduplication and limits. Recipient filtering alone cannot select one specific order.

## Reproduction and tests

PowerShell, independent temporary output. No release tasks.

    $tmp = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ('ats-wi129-' + [guid]::NewGuid().ToString('N')))
    $tmp.FullName
    $init = Join-Path $tmp 'isolated.gradle'
    Set-Content -Encoding ASCII -LiteralPath $init -Value ("beforeProject { p -> p.layout.buildDirectory.set(new File('" + $tmp.FullName.Replace('\','/') + "/out')) }")
    .\gradlew.bat --offline --no-build-cache --no-configuration-cache --no-daemon --project-cache-dir (Join-Path $tmp 'cache') -I $init -PsalesCandidate=true --max-workers=2 test --tests '*SalesBillingDispatchScopeTest' --tests '*BillingMailOutboxIntegrationTest' --console=plain

BUILD SUCCESSFUL in 1m 39s. XML under %TEMP%/ats-wi129-e844a95b35454c9eb7728e824ff19ab1/out/test-results/test. BillingMailOutboxIntegrationTest 9, SalesBillingDispatchScopeTest 2. Total 11 passed, zero failures, errors or skips. Deprecation and unchecked-use compiler notes.

## Risks, rollback and follow-up

Remove only this test and the two WI129 reports to revert. No application change in WI129. No actual relay, provider, merchant, inbox, MySQL, customer data, or external send verified. WI130 must bind one exact order, proof, member and mailbox before a claim. WI121 retains the external and ⑱ holds.
