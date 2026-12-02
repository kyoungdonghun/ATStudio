# WI-20261203-ATS-003 operational mail

## Scope and evidence owner

**Final bounded result, December 3, 2026 KST.** MA ran the reviewed sender bundle `10a02dfa…42479` with the pinned candidate and recorded `TEN_SENS_ACCEPTANCES`, exit 0. The designated Gmail search went from zero matching messages before sending to ten afterward. Each of the ten expected types appeared once. All ten were in the inbox and zero in spam. The received marketing subject was `(Ad) (광고) [AT.M] 이벤트 안내`. All application events, including the opted-in marketing case and administrator roles, were synthetic. Real SENS delivery and Gmail placement were verified for this mailbox. This campaign is complete.

The last measured SENS service usage before dispatch was 17 recipients. Adding the ten accepted deliveries gives 27 against the monthly allowance of 1,000, with zero projected incremental KRW. Month-end invoicing remains open. Production deployment and activation, real customer or administrator delivery, independent backup failure detection and operator acknowledgment remain outside the completed acceptance.

The December 3 REQ approved individual inquiry and privacy-rights handling, operator reconciliation and backup alerts, and a bounded acceptance for the remaining ten SENS message types. WI003 implemented the local application, relay and test harness. MA owns the independent SENS usage observation, live operator run and mailbox readback. The starting working tree was main at 1e08b9b with existing uncommitted work. No changes were committed.

The handoff references the four Tier 0 standards (core principles, development, documentation and glossary), security policy, REQ-20261201-ATS-004 and its WI007–011. The approved current scope is [REQ-20261203-ATS-001](../user/REQ-20261203-ATS-001.md). The previous six-message campaign and the separate same-order payment receipt retain their original ledgers and results.

## Normal application paths

- The authenticated member opens `/questions/new`. Privacy access, correction, deletion, restriction and withdrawal are selectable. The API forces these categories private, disallows file attachments and retains the existing owner/admin read checks. Members and administrators use the existing question detail and administrative queue. The operation records a request that an administrator can verify, answer and resolve. A request itself performs no identity disclosure or irreversible account action.
- `QuestionService` publishes a member acknowledgment and an operator alert in the originating transaction. An administrator's answer to another user's question and terminal status updates notify the owner. Only ticket IDs and fixed handling status appear in the messages. Raw answers, questions, files and proof of identity stay outside the mail. Billing reconciliation and new inquiry notices route only to the private administrator configuration. The protected contact is also shown on member mail.
- `BillingMailEvent`, `BillingMailOutbox`, `OperationalMailSender`, `AuthenticatedBillingRelay` and `NcpMailTransport` are the application transport paths. An unchanged current price request is checked against the recipient's current choice/plan at claim. A suppressed request may rearm on restored eligibility before provider submission. Accepted or unknown claims remain final.
- `scripts/deployment/backup/alert_delivery.py` reserves one stable incident from the independent monitor before SMTP. The SENS path verifies local host/port/user and a 235 authentication reply. A fixed backup reason-code body goes to the protected administrator route. Actual monitor installation, recovery exercise and the owner's acknowledgment are separate operational evidence.
- `deploy/single-vps/restricted-mail/relay.py` and the native `SalesMailSubmit.java` verify envelope, one recipient, accepted type and body. Operational sales activation uses the approved application audience for member mail and a protected hash for operator types. The service verifies the release JAR and native sender class digests. The independently approved production monthly/daily caps and cadence apply. The shipped policy examples are inactive. The [deployment guide](../../deploy/single-vps/restricted-mail/README.md) and [backup guide](../../deploy/single-vps/backup/RECOVERY-ALERTS.md) document both scopes.
- `src/main/resources/schema.sql` and `scripts/database/manual-wi20261203-003-operational-mail.sql` extend existing categories and the outbox audience constraint. WI003 adds zero database tables.

## Bounded acceptance

| Stage | Candidate event | Routing role in isolated trial |
|---|---|---|
| 15 | Subscription cancellation request | Member |
| 17 | Payment reconciliation required | Administrator |
| 18 | Price-change consent requested | Member |
| 19 | Inquiry or rights request received | Member |
| 20 | Inquiry processing result | Member |
| 21 | New inquiry | Administrator |
| 22 | Missed backup capture | Administrator |
| 23 | Unfavorable terms update | Member |
| 24 | Privacy policy update | Member |
| 25 | Explicitly synthetic, opted-in marketing | Member |

All ten roles resolve to the same designated Gmail mailbox. `OperationalNoticeFixture.java` uses the application event factories, pricing service copy and campaign renderer. The backup fixture uses the production backup body renderer. `OperationalSmtpFixture.java` builds and sends the actual MIME to the loopback relay. The native sender checks the application-rendered message shape and sets the provider advertising flag only for stage 25. The policy links and opt-out token in this bounded fixture represent synthetic records. Public deployment, actual campaign enrollment, real operator receipt and end-user exercise of those links require separate evidence.

`scripts/validation/feature-trial/operational_mail_trial.py` binds the candidate JAR, runner and compiled workers to reviewed hashes. It uses a new private campaign directory with ten fixed fingerprints, the relay SQLite journal and exclusive per-stage claims/confirmations. It requires same-day December usage from 17 through 990 and the enrolled routing hashes. Only a private operator TTY after the exact SEND 10 confirmation resolves the SENS credential. An ambiguous result stops before another submission. Preserve claims and compare the provider and Gmail records. No credentials, addresses, message IDs or provider IDs belong in this evidence.

MA measured 17 delivered recipients in 17 rows from December 1 midnight KST to the December 3 observation. Full bounded volume projects 27 of the 1,000 monthly free recipient allowance. Incremental cost under that projection is KRW 0. Invoice reconciliation remains separate. No subagent performed remote submission.

## Local verification and rollback

The Windows candidate is built separately under `build/WI-20261203-ATS-003/candidate`. Reproduce with the isolated Gradle init script and an offline `bootJar`, then run the reviewed hash-bound `operational_mail_trial.py dry`. Unit suites are `test_operational_mail_trial`, `test_billing_relay`, `test_alert_delivery`, `test_monitor_runner`, `QuestionServiceTest`, `NcpMailTransportTest` and `BillingMailOutboxIntegrationTest`. The three question-list, detail and administrative Vitest files passed 26/26. Frontend typecheck and changed-file ESLint passed. The legacy billing relay suite passed 3/3, backup alert suite 11/11 and independent monitor runner suite 7/7. Dry credential fields are synthetic. Local SMTP acceptance alone cannot establish Gmail receipt.

Disable dispatch and suspend the relay to stop submissions. Retain all claims and outbox rows for reconciliation. Adding enum members is backward-compatible for existing records, but reverting code that reads newly populated enum values requires a sales release migration plan. No live database migrations, backup activation or public deployment were performed by WI003.

## December 3 release candidate and guard results

WI001, WI002 and WI003 froze their main sources before the isolated final JAR build. JAR SHA-256 `3263317fac9def3e8b184fcef3c300f1eb03b7cd4ec6b06deabbba6e00058a00`; sender bundle SHA-256 `10a02dfa616a27f6bbb1f0b0962f69da79f5e7b307ca68a9ee90bc264fc42479`.

```powershell
python -I -B scripts/validation/feature-trial/operational_mail_trial.py dry --jar-sha256 3263317fac9def3e8b184fcef3c300f1eb03b7cd4ec6b06deabbba6e00058a00 --review-sha256 10a02dfa616a27f6bbb1f0b0962f69da79f5e7b307ca68a9ee90bc264fc42479
```

The authorized operator entry changes `dry` to `send` and adds `--usage-date 2026-12-03 --month-used 17` for MA's dated observation. Verify a new same-day observation before a later launch. The runner defaults to the isolated candidate JAR under the repository root. MA records the provider and mailbox evidence after dispatch.

An intermediate runner (`d9997614…e431`) passed local dry checks before independent review found an evidence-provenance gap on a resumed campaign. The final runner writes the campaign ID, exact ten stages, recipient digest, JAR digest and sender bundle digest in an exclusive private manifest before creating the ledger. A changed identity or a nonempty prior directory without a manifest stops recovery. No live send was run using the intermediate runner.

The WI002 independent reviewer reran the final pinned candidate on December 3. All 10 local authenticated SMTP stages and 9/9 guard tests passed. The reviewer confirmed campaign provenance protection, released port 19125 and approved the bounded MA-only handoff. The results through this checkpoint cover local preparation.

The author ran the final digest-bound local SMTP path through all 10 stages, ending with `TEN_LOCAL_DRY_ACCEPTANCES` and exit 0. The [sample deployment manifest](../../deploy/single-vps/restricted-mail/operational-artifacts.json.example) records the final JAR and the native sales workers compiled by javac 17.0.12 with `--release 17 -proc:none -encoding UTF-8`. Validate those installed files against the authorized artifact set when deploying.

The December 3 offline Gradle run passed 95/95 cases across 12 JUnit suites, including 14 real-service renewal command tests with a synthetic provider, 15 renewal service cases and three payment transaction fence cases. WI003 independently reviewed the two lock-protected consent checks before renewal claim and authorization, the prior approval/reconciliation paths and the selected plan and period-specific decision. WI003 found a suppressed price-consent request that did not reappear if a member returned to a plan. WI001 corrected the audience query, and WI003 rearmed only restored, never-submitted rows. The transactional rearm and accepted duplicate regression passed. New operational relay tests passed 9/9 including the actual Python backup sender through authenticated SMTP to the local sales relay and a fake provider. The reviewed deployment manifest rejected a changed native worker and the date/volume guard rejected stale, understated and over-budget attempts.

## Git closeout: private routing approvals

The release source now resolves the previously approved recipient, service, contact, host and test-merchant fingerprints from operator-controlled files. The deployment guide specifies the per-platform location and required permissions. These fingerprints and private references are excluded from Git. The approved routing remains independent of the candidate inputs. Generated worker hashes were refreshed in the example manifest using javac 17.0.12.

With the same candidate JAR, the revised operational runner SHA-256 is `57c2ca28ddf24127e35c02953201537ccfc4b02db564836ac0a21b0ad0d7025a`. All ten local authenticated SMTP stages passed with external side effects disabled. All ten operational guard tests passed, including missing and mismatched pins. The December 3 ten-message external inbox receipt above remains bound to the earlier runner; no further provider calls or charges were made for this closeout. Provision the protected references on the target before switching to these workers.

Clean checkout replay (December 3): run `.\gradlew.bat --offline bootJar`, then `python -B scripts/validation/feature-trial/test_automatic_mail.py`, `python -B scripts/validation/feature-trial/test_billing_relay.py`, and `python -B scripts/validation/feature-trial/test_billing_relay.py --journey`. The account and billing relay suites each passed 3/3. The journey exercised the committed cancellation through authenticated loopback SMTP and native dry validation (32/32 Java cases). It uses the normal build JAR; the historical pinned application replay keeps its original artifact hash check. No cloud mail or payment occurred.
