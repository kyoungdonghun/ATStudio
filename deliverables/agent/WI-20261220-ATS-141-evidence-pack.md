# Evidence Pack · WI-20261220-ATS-141

## Summary and DoD

Original ⑮. Local Windows qa-integ verification on 2026-12-20 KST, main 207627434fa350a8908f9d4eb02d1115a9ce9496 plus working changes. [Summary](../user/WI-20261220-ATS-141-summary.md). Separate disposable fixtures covered the PC application startup, a direct HTTP check and the browser journey. Every fixture used local synthetic records only.

- [x] Verified the restricted application, real service transactions, isolated MySQL 8.0.45, Chrome, same-origin edge and authenticated loopback SMTP with synthetic capture.
- [x] One verified individual, one monthly STANDARD order and quote, five confirmations plus renewal consent, KRW 9,900 now and next, one first attempt, one synthetic issue and charge, one verification and one matching receipt.
- [x] Checked callback replay without another confirmation POST and direct duplicate refusal on separate fixtures. No original download, license or refund. Local ports returned to zero listeners.
- [x] Kept all external effects out of the rehearsal. The provider and browser SDK were test doubles. No external TEST, LIVE, production, real credentials, user records, SENS delivery or recipient inbox.

## Reference documents

[Handoff](WI-20261220-ATS-141-handoff.md), [REQ](../user/REQ-20261220-ATS-031.md), [WI134](WI-20261220-ATS-134-evidence-pack.md), [WI137](WI-20261220-ATS-137-evidence-pack.md), WI138 edge/browser, WI140 PC application and WI142 SMTP. MA injection per .claude/config/context-injection-rules.json, qa-integ [0]. Tier 0 docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md. Tier 1 docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md. Tier 2 docs/index.md, docs/templates/eval-report-template.md and .agents/skills/react-best-practices/AGENTS.md. WI100 supplies the baseline distinction between local and external evidence.

## Evidence and changes

- [Rehearsal](../../scripts/validation/sales_pc/rehearse.py#L34) fixes the synthetic migration release, checks the dedicated PC archive and extracts its BOOT-INF classes and libraries into the disposable fixture. The Java 17 test launcher is compiled separately and is absent from the JAR. This tested the packaged classes via SalesPcTest.application. It did not run the real provider or the standalone production entry.
- [Launcher](../../src/salesReleaseTest/java/com/atstudio/atstudio/config/SalesPcRehearsal.java#L17) restricts inputs to the offline fixture, substitutes the concrete Toss adapter before bean instantiation and checks its actual target class. Lines 47–82 implement the five HTTP methods locally. Issue and charge are counted once, the amount, order, customer, key and idempotency binding are checked, buyer name and email must be absent and other operations fail.
- [Order guard](../../src/salesRelease/java/com/atstudio/atstudio/service/SalesTestConfirmation.java#L122) and [regression](../../src/salesReleaseTest/java/com/atstudio/atstudio/service/SalesTestConfirmationTest.java#L200) correct the first direct HTTP observation. Completed replay returns the existing invalid-order business response. Processing, uncertain and provider-approved but locally unfinished orders return a 409 review hold. No retry instructions or new charge. Request and quote errors are separate from merchant and connector failures.
- [Ledger checks](../../scripts/validation/sales_pc/rehearse.py#L61) compare the sole verified new account, untouched existing sessions, consent, agreement, one paid order, approved period, charge and matching ACCEPTED event. [Browser and SMTP](../../scripts/validation/sales_pc/rehearse.py#L171) use WI138 and the offline WI142 listener. Only fixture verification data crosses the child pipe. No links, message bodies, secrets, order or payment IDs are retained in this report.

## Reproduction

Use PowerShell from the repository root with the WI138 pinned frontend output and a local Playwright installation. The profile has a separate build directory. The default sales release and pricing profile were left in place.

    $env:ATS_SALES_RELEASE_ID='ats-pc-15-20261220'
    .\gradlew.bat --offline --no-daemon --max-workers=2 -PsalesRelease=true prepareSalesRelease test --tests "*SalesTestConfirmationTest" --tests "*SalesPcOrdersTest" --tests "*SalesTestReceiptIntegrationTest"
    $env:PLAYWRIGHT_MODULE=Join-Path $env:LOCALAPPDATA 'npm-cache/_npx/e41f203b7505f1fb/node_modules/playwright-core'
    python -B scripts/validation/sales_pc/rehearse.py

## Commands, outputs and tests

1. Initial isolated PC build passed in 29s. SHA-256 ddd7a4bb2f6bda14ad50dd0a21ac0bb4b869b880deeac9c28a2f8bbea972b670. The synthetic startup smoke test rejected the admin reconciliation route and original download with 403. The WI140 SMTP timeout update produced SHA-256 54a51ef72ea9e6a6fc48bcced6ba4d091c8d30eb71c896045c501e8d4594b815 in 17s. Direct signup and payment succeeded. A duplicate POST did not cause another issue, approval or notice but returned HTTP 500. This response classification was corrected before final verification.
2. Final dedicated build and JUnit run succeeded in 1m 20s. See build/wi141/recheck.log and build/sales-pc-java/test-results/test XML. SalesTestConfirmationTest 23, SalesPcOrdersTest 2 and SalesTestReceiptIntegrationTest 18. All 43 passed with no failures, errors or skips. These repeat the WI137 selection. Existing deprecation and unchecked-operation compiler notes remain. In-flight duplicate 409 and completed invalid-order status are asserted. The archive build/sales-pc-java/libs/ATStudio-0.0.1-SNAPSHOT-sales-release.jar had SHA-256 **5a306057f4a2daab94e9903e83d27edabddc56c5cf11f4a52c5e828132bbeba2** before and after the browser test.
3. The browser run passed on its first invocation. The real Chrome journey crossed ports 19413 and 19412, the disposable database and the AUTH relay on 19125. Replaying the callback did not initiate another confirmation POST. Exactly one local issuer call, one charge call, one verified signup and one accepted payment notice. Verification and receipt claim and acceptance markers matched. The denied routes returned 403. The JAR contains the PC classes and excludes SalesPcRehearsal.
4. Separate direct loopback HTTP regression on the same final digest, with a fresh synthetic database. The request sequence was capabilities 200, signup 201, verification 200, login 200, prepare 201, consent 200, confirm 200 and identical confirm 400. The same verify_ledger check passed. The launcher recorded a single issue and charge and one accepted notice. There were no remaining listeners on 19125, 19412 or 19413 after teardown.

## Risks, rollback and chain

Each run deletes its temporary synthetic database and mail capture. Never use this harness to reconcile an external attempt. Real merchant matching, external availability, popup or callback interoperability, sender acceptance, delivery, billing-key cleanup and physical recovery require separate evidence. Preserve any unknown real claim and review it before disposal. To withdraw the rehearsal, remove only its test launcher and Python script after downstream imports have been retired. Keep the PC entry closed and retain the server-side duplicate checks. WI139 aggregates these results. ⑱ remains on HOLD.
