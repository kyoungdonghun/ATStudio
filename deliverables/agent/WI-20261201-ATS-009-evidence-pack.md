# WI-20261201-ATS-009 · Merchant TEST and restricted sales-mail acceptance

## Scope and execution status

### Hosted registration rehearsal · December 2 KST

RE added a separate [hosted TEST operator](../../scripts/validation/feature-trial/hosted_toss_trial.py) and [private single-operation adapter worker](../../scripts/validation/feature-trial/HostedTossStep.java). Both use the sealed December 1 application JAR specified below. The launcher emits a randomized loopback URL. Only the merchant TEST client key and random customer reference go to the official JavaScript SDK. The one-use successful return must match the same customer. Card details are entered on the provider's hosted page. The merchant secret enters through a matching clipboard fingerprint or masked local console. The worker uses a private process pipe and the application adapter for each monetary call. No values from the operator clipboard were read during rehearsal.

The separate private campaign reserves issuance, its sole KRW 1,000 charge, full refund and deletion before submission. Recovery checks the exact order, total, currency, provider status and payment reference. A lost successful response can be resolved by authoritative lookup. A consumed charge or refund cannot be replayed. DPAPI binds the temporary cleanup key to the merchant pair, order and customer. Recovery uses it only for deletion. An uncertain deletion retains the encrypted key and requires merchant-side confirmation of active status before a single explicit cleanup retry. An issuance interruption before the key reaches the private journal needs merchant-side inspection. The previous card-number trial remains separate.

Local commands from the repository root:

```powershell
python -B -m unittest discover -s scripts/validation/feature-trial -p test_hosted_toss_trial.py -v
python -I -B scripts/validation/feature-trial/hosted_toss_trial.py dry
```

All 12 [regression cases](../../scripts/validation/feature-trial/test_hosted_toss_trial.py) passed on Windows. They exercised a synthetic provider, actual current-user DPAPI and loopback-only callbacks. The dry run compiled both workers against the pinned JAR and verified DPAPI round-trip. Official SDK and merchant API requests during these checks were zero. The operator invocation is `python -I -B scripts/validation/feature-trial/hosted_toss_trial.py start --no-browser --review-sha256 <reviewed-digest>`. It takes `ATS_WI009_TOSS_CLIENT_KEY`, `ATS_WI009_TOSS_CLIENT_SHA256` and `ATS_WI009_TOSS_SECRET_SHA256` from the invoking process. The same invocation with `recover` reconciles a reserved trial. MA owns the first external run and its outcomes.

WI010 independently recomputed the source bundle SHA-256 `6370d35dfb6bfb5b88eb83668beedd5f676e1a529d33aaa173a1a68846eb3926` and JAR digest `ea2fca33df269d1829be4e476f11d4c42026fbf25376234cdccd384896793aaf`. The reviewer reproduced the 12 tests and isolated dry launch, checked additional callback replay and uncertain outcomes, and released these exact bytes for the designated merchant TEST run.

### Subsequent designated merchant TEST · December 1 KST

MA inspected the official API log for a separate run after mail-only acceptance. The provider issued a TEST billing key, then returned the intentional rejection for the forced-failure fixture. The separate normal KRW 1,000 approval call returned HTTP 400 `NOT_SUPPORTED_CARD_TYPE`. No successful TEST charge was observed and the refund stage was never reached. MA observed an empty payment history in the merchant TEST dashboard. The cleanup DELETE returned HTTP 500 `FAILED_INTERNAL_SYSTEM_PROCESSING`, leaving key deletion unverified. RE checked the preserved local claim and the redacted two-stage receipt. It contains exactly `BILLING_KEY_ISSUED` and `FORCED_DECLINE`.

Toss explicitly says it supplies no dedicated domestic test card number. Its valid-prefix allowance applies to billing registration. Its FAQ names the billing agreement and the amount among factors worth checking for this error. The request amount excludes a zero-amount cause; the merchant configuration and card-specific cause remain undetermined. No officially guaranteed alternative domestic billing approval fixture was identified. RE changed no test data, replayed no request and kept the claim intact. [Toss test FAQ](https://docs.tosspayments.com/blog/how-to-test-toss-payments), [billing guide](https://docs.tosspayments.com/guides/v2/billing/integration), [error FAQ](https://docs.tosspayments.com/resources/faq).

### Final observed restricted delivery · 2026-12-01 23:29 KST

MA verified a successful mail-only console receipt, six distinct campaign reservations and six corresponding SENS acceptance receipts. Before this trial, the mailbox query for these messages returned zero. After the run it returned six distinct messages in the designated Gmail account. Each of the following exact subject searches with Gmail's `in:inbox` condition returned one message.

| Subject | Inbox matches |
|---|---|
| [AT.M] 결제가 완료되었습니다 | 1 |
| [AT.M] 구독 변경이 확정되었습니다 | 1 |
| [AT.M] 구독 결제 3일 전 안내 | 1 |
| [AT.M] 구독 갱신 결제 실패 안내 | 1 |
| [AT.M] 구독 자동 갱신이 중단되었습니다 | 1 |
| [AT.M] 환불이 완료되었습니다 | 1 |

The native sender delivered application-rendered synthetic billing events to exactly the single authorized mailbox. Actual charge and refund count was zero. Cancellation remained a local rendering check. The previously measured ten December mail deliveries plus these six yield a calculated total of sixteen within the monthly free allowance. The final invoice was not inspected.

MA verified that Toss was skipped in the successful mail-only run. The earlier read-only merchant TEST request returned HTTP 401 `UNAUTHORIZED_KEY`. The merchant dashboard required sign-in. Current merchant TEST charge/refund acceptance remains open. The historical pre-send and launcher records below retain their original timing.

Owner RE, 2026-12-01 KST, Windows development machine, branch `main` at `1e08b9b` with concurrent approved source changes. [Approval](../user/REQ-20261201-ATS-004.md) and [handoff](WI-20261201-ATS-009-handoff.md). The [current decision entry](../../docs/index.md#current-decision-entry), the four Tier 0 documents and the [payment security policy](../../docs/policies/security-policy.md) govern scope and custody. The [account trial](WI-20261201-ATS-004-evidence-pack.md) established a prior, separate three-message account flow.

| Check | Owner and result |
|---|---|
| Merchant TEST credential | RE confirmed matching TEST-format local client and secret roles. A single TLS-authenticated read of a new random order on the official payment endpoint returned HTTP 401 `UNAUTHORIZED_KEY`. Current local and historical acceptance/rehearsal references contained the same secret. No distinct process/user/machine TEST override was available. |
| Merchant financial simulation | No billing-key issuance, charge, refund, lookup of a real customer order or LIVE call resulted from that preflight. A new valid test secret is required. A masked, process-only operator flow is prepared. |
| SENS tariff and billing month | MA inspected the Korea console, all projects, at 2026-12-01 KST. One Mail project was present. The interval from November 30 22:48 through December 1 23:59 included ten one-recipient successful rows, all dated December 1. Public Korean tariff includes 1,000 monthly email deliveries. At this snapshot six more would give at most 16 and KRW 0 incremental mail charges. It is a measured count plus a conditional calculation. The eventual provider invoice is outstanding. [Korea regional tariff](https://www.ncloud.com/charge/region/ko) and [SENS product scope](https://guide.ncloud-docs.com/docs/sens-overview). |
| Recipient and operator | Private routing configuration pins the designated trial inbox, SENS service and operator support mailbox by digest. The previous local ID 1 trial recipient differs. The new runner reads the approved private routing file, limits external mail to the designated inbox and keeps the support address in the message footer. |
| External delivery status at author handoff | Zero new SENS sends. Acceptance, provider final delivery and inbox/spam receipt are separate later observations owned by MA and recipient. Operator reconciliation and backup alerts are outside the six trial messages. |

The current Toss guide requires the account's development/test merchant key and documents synthetic card registration and simulated payment. The test runner uses its public dummy fixture, a fresh random customer and separate disposable order references. It passes no customer email to Toss. The September acceptance record includes successful initial charges, upgrade, renewal rejection/recovery and refund for the older test fixture. It does not establish current merchant authorization. [Toss billing guide](https://docs.tosspayments.com/guides/v2/billing/integration-api), [Toss test environment](https://docs.tosspayments.com/guides/v2/get-started/environment), [September recorded acceptance](../../docs/payment/acceptance-test-checklist.md#2026-09-08-acceptance-record).

## Executable evidence

- [Operator console](../../scripts/validation/feature-trial/Invoke-BillingNoticeAcceptance.ps1) offers the optional masked Toss TEST first and then the independent SENS synthetic mail trial. Only the visible operator can type SEND. Existing DPAPI material is used in memory after that decision. Source review and JAR SHA-256 arguments bind the candidate. Either requested step failing produces a nonzero exit status and separate sanitized operator receipts.
- [Bounded runner](../../scripts/validation/feature-trial/billing_notice_trial.py), [application mail fixtures](../../scripts/validation/feature-trial/BillingNoticeFixture.java), [Toss adapter fixture](../../scripts/validation/feature-trial/TossNoticeTrial.java) and [guard tests](../../scripts/validation/feature-trial/test_billing_notice_trial.py). Java fixtures use the application classes in the supplied JAR. The sales trial calls the candidate event factories and renderer, then the restricted native sender and application SENS transport. SMTP, outbox routing and business event capture are examined separately in WI007/008/010.
- The six delivery slots cover payment success, change confirmation, D-3, failed renewal, stopped renewal and refund success. Cancellation is the seventh dry rendering. The events use an expressly fictitious plan or test order. No address, key or live member record is used in the fixtures.
- SENS holds a fixed campaign reservation for each of the six kinds before any send and persists confirmed outcomes. A previously accepted slot is skipped. A missing receipt after claim stops further submissions. Operator access to local keys is permitted only through the interactive sender. An early local metadata check opened the protected reference in memory to check the number of fields before the earlier operator-only custody decision was communicated. No key value was displayed or retained and no provider request was made by that check. The final code enforces TTY and SEND before secret access.
- Toss takes a new TEST secret with hidden terminal input. It requires the official authenticated not-found response before reserving both order references, performs one specified TEST rejection and one KRW 1,000 TEST charge through the application adapter, verifies the authorized order, requests a single full TEST refund, checks CANCELED and deletes the disposable test billing key when it was returned. A prior claim triggers read-only lookup of both order references. A process loss before returning a billing key can require provider assistance.

## Verification and reproducibility

The initial isolated `bootJar` passed. The preliminary JAR SHA-256 was `9bd8f7a2697f8760cfbaecc710543943be8c1ed7afcf497624cf288046f3cb20`. The provider fixture compiled, and seven actual candidate event/render and SalesMailSubmit dry checks passed before independent review. No remote request was made by the dry checks.

Seven in-memory guard tests passed after correcting a fixture clock mock. They cover six-slot replay, uncertain delivery after restart, cost/date bounds, noninteractive refusal, 401 rejection, both-order read-only reconciliation and incomplete previous claims returning a nonzero result. The PowerShell parser accepted the launcher. The reviewer-bound digest covers the launcher, Python orchestrator and every compiled Java source. The extracted JAR bytes and each Java input are fixed for the duration of a run.

```powershell
python -B scripts/validation/feature-trial/test_billing_notice_trial.py
.\gradlew.bat -I build/WI-20261201-ATS-009/isolated.gradle --offline --console=plain bootJar
python -I -B scripts/validation/feature-trial/billing_notice_trial.py sens-dry --jar $reviewedJar --sha256 $jarDigest
python -I -B scripts/validation/feature-trial/billing_notice_trial.py toss-dry --jar $reviewedJar --sha256 $jarDigest
```

The isolated Gradle init file sets the project build directory to `build/WI-20261201-ATS-009/gradle`. On independent focused execution, initial JUnit XML showed 39 tests, zero failures, errors or skips across recurring renewal (9), payment refunds (14), registration/monetary timestamps (6), cancellation (4) and outbox (6). These H2 and simulated-provider results overlap author coverage and do not validate official payment execution.

### Final independent candidate, 23:23 KST

RE rebuilt the frozen application in a dedicated Gradle project cache and output directory. A previous parallel run using a shared Gradle project cache lost its isolated class output during testing and reported an initialization-time `ClassNotFoundException` for `AuthenticatedBillingRelay`. Its packaged JAR remained intact. The fresh independent build completed successfully in 76 seconds and yielded the identical JAR bytes at both paths. All **44 tests in six classes passed**, zero failures, errors or skips. The final class totals were cancellation 4, monetary timestamps 6, real loopback SMTP authentication 3, outbox 7, refunds 14 and recurring renewal 10. Compiler notes for existing deprecated/unchecked test APIs and the JVM class-sharing warning were present.

| Frozen result | SHA-256 |
|---|---|
| Both `build/WI-20261201-ATS-009/{gradle,sealed}/libs/ATStudio-0.0.1-SNAPSHOT.jar` files | `ea2fca33df269d1829be4e476f11d4c42026fbf25376234cdccd384896793aaf` |
| Six-source runner/worker/console bundle | `baf1e103fb467af0a3ce1f0c85e8342f0b5e944f78b807430c886e9af2a3e5ce` |
| Operator PowerShell launcher alone | `4724db041c6381d8ef40ada35e4d1efeb822fbd6c346d9a33a1e2a164179fd52` |
| Sorted main-source path and content digest aggregate | `931764822ef6322c42fbafeab631f8f0e2f82e754c011f93fdae4199b5c16c91` |

All 678 packaged application classes matched the isolated compiler outputs byte-for-byte and the packaged application configuration and schema matched the current source files. The packaged provider library contained the SMTPTransport required by the authenticated relay. Against this final JAR, all seven sale templates passed actual candidate rendering and native local validation, and the Toss worker compiled with zero external calls. The exact Windows invocation for independent test reproduction follows.

```powershell
.\gradlew.bat --project-cache-dir build/WI-20261201-ATS-009/isolated-project-cache -I build/WI-20261201-ATS-009/sealed.gradle --offline --console=plain bootJar test --tests '*RecurringRenewalCommandIntegrationTest' --tests '*PaymentRefundResilienceIntegrationTest' --tests '*BillingAgreementChargeTimestampIntegrationTest' --tests '*BillingAgreementCancellationTransactionIntegrationTest' --tests '*BillingMailOutboxIntegrationTest' --tests '*AuthenticatedBillingRelayTest'
```

The final init file sets only the project build directory to `build/WI-20261201-ATS-009/sealed`. XML receipts are under its `test-results/test` subdirectory. The reviewed launcher needs `-CandidateJar`, `-JarSha256`, `-ReviewSha256`, `-UsageDate` and `-MonthUsed`. MA owns later console and mailbox receipt reconciliation.

### December 1 operator launcher correction

MA reported that the operator skipped Toss and the original window closed before the mail SEND prompt. Its first run produced zero provider reservations and zero console receipts. On this Windows host, `Get-Command python.exe -CommandType Application` enumerated both the WindowsApps alias and the install manager. Re-running the original command expression with the harmless `--version` argument reproduced `CommandNotFoundException` before Python started. The first operator window's terminal output was unavailable.

The corrected launcher selects one installed Python executable excluding the Store alias, resolves the actual interpreter, verifies the path and Python version, and invokes the scalar path. A mail-only invocation bypasses the optional TEST decision. Interactive failures keep the console open for acknowledgement. It still requires the designated-recipient SEND decision before accessing the protected mail credential.

The corrected bundle digest supersedes the earlier operator-tool digest above. The runtime JAR digest remains `ea2fca33df269d1829be4e476f11d4c42026fbf25376234cdccd384896793aaf`. Current runner bundle `3544c890b41514d007da1cafe8c559a29631e1bbc5320f367d509b253d6ab053`. Current PowerShell launcher `a704499758baeed7c3082200243eea30395870246ba241cd944da07171f1f615`.

The host suite passed eight tests including a PowerShell subprocess exercising the real resolver against an isolated synthetic worker. The exact final launcher with `-MailOnly -DryRun` also returned zero after verifying its own bundle, the sealed runtime JAR and all seven rendered templates. The independent reviewer used an isolated Windows PTY and observed the real confirmation guard, a synthetic cancellation at SEND, separate unconfirmed/skipped statuses and the subsequent acknowledgement before exit. These checks read no provider credentials and submitted nothing. The operator uses the same invocation without `-DryRun` after review.

## WI010 review contribution

RE reviewed payment finalization, recovery, D-3 selection and dispatch, cancellation, refund and owner routing. The confirmed business transaction records the outbox without SMTP I/O; unsuccessful/uncertain financial results produce no success email. Received events in two-user fixtures were attributable to the matching account. Refund capture follows successful transaction-ID validation and the fenced refund state transition. Payment registration-only orders do not create monetary receipts.

RE found that an eligible D-3 reminder captured, suppressed after cancellation, then made eligible again the same day could never send because its original fingerprint was already consumed. The corrected query excludes whitespace-only billing keys. On a matching current D-3 capture the outbox now reopens only a never-attempted suppressed row and refreshes its display details, including a changed plan name. The independent regression observed one eventual dispatch and preserved accepted and uncertain rows.

## Recovery and limits

Preserve the two private campaign directories under the existing local operator store. Never delete reservations to retry or reuse an outcome-unknown order. Recover through scoped provider readback. The operating host and database were untouched. Excluding the local operators' protected routing reference and the private claim/receipt files, rollback consists of withdrawing these new validation files. No external deployment, public signup, operator-alert delivery, marketing email, real payment or Git commit was made here.

## December 2 KST · executed merchant hosted TEST and subsequent local callback repair

MA reported two attempts in the designated merchant TEST environment using the independently reviewed bundle `6370d35dfb6bfb5b88eb83668beedd5f676e1a529d33aaa173a1a68846eb3926` and the pinned JAR above. The first hosted registration failed before key issuance and left zero financial events. The exact provider failure code was not captured. A distinct card on the second attempt completed a single KRW 1,000 TEST charge and full refund. The observer reported the following markers in order:

```text
ISSUE_CLAIMED KEY_ISSUED CHARGE_CLAIMED CHARGE_ACCEPTED LOOKUP_DONE
REFUND_CLAIMED REFUND_ACCEPTED LOOKUP_CANCELED DELETE_CLAIMED KEY_DELETED
HOSTED_TEST_CONFIRMED
```

The accepted charge and full refund were verified by readback of the same order. The hosted session's temporary encrypted cleanup key file was absent after deletion. The December 1 card-number API used a different issued key and its earlier deletion remains unconfirmed. The six synthetic SENS/Gmail receipts above belong to the separate December 1 mail trial.

RE changed only the local hosted callback diagnostic and its regression suite. A matching success return prints `HOSTED_REGISTRATION_AUTH_RETURNED` and passes the transient auth key to existing issuance. The financial outcome is established by the separate worker stages. A failure return produces `HOSTED_REGISTRATION_FAILED` with an exact allowlisted code or `UNCLASSIFIED`. A 15-minute wait without an accepted callback produces `HOSTED_REGISTRATION_TIMEOUT`. Raw query, message, auth and card fields are excluded from diagnostic text. Failures and timeout exit before financial claims. The local tests exercise `REJECT_CARD_COMPANY`, `PAY_PROCESS_ABORTED` and `PAY_PROCESS_CANCELED` separately, plus missing and unrecognized codes. [Official Toss billing guide](https://docs.tosspayments.com/guides/v2/billing/integration)

The same two rehearsal commands above passed with **18 tests, zero failures** and a clean isolated dry run. The new local diagnostic bundle SHA-256 is `6c9ac84bcea2a7fd4d10007982b1dcb7d9cb63ebed7e77695a16be4923e15756`. These checks used synthetic inputs and loopback traffic, with zero external requests. No additional charge, refund or mail was submitted, and the previous private receipts were preserved.

## December 2 KST · additional single-order sales application trial

The [same-order operator](../../scripts/validation/feature-trial/sales_order_trial.py) runs the [application checkout harness](../../scripts/validation/feature-trial/SalesOrderJourney.java) against the December 1 sealed JAR and H2 2.4.240 (SHA-256 `29b70e427cc1c40cdc376283adbb0cc62853073797bb5fe5761f81fe73d57ce0`). A fresh current-user DPAPI record protects the random H2 file and billing-encryption credentials. The merchant TEST client/secret pair and one authorized recipient are fingerprint-bound. The operator enters `SEND` in an interactive console before unlocking the protected SENS sender. The runner checks the supplied KST day and same-month count again at submission. Only current free capacity through message 1,000 is eligible.

The application prepares one KRW 1,000 subscription order. Only the Toss hosted page receives card entry. After the callback the application must find the same paid order, matching payment and member, active grant, period and matching success outbox row. The authenticated SMTP relay on 127.0.0.1:19125 checks this exact order number, approved amount, success subject, outbox fingerprint and designated recipient before reserving a single permanent provider slot. Claim and receipt must agree with the committed event and the relay ledger's sole accepted row. Closing the test uses the application's admin refund procedure and member billing-agreement cancellation. The relay is disarmed before cleanup. Refund and cancellation notices remain undispatched. A stale grant or a different order cannot authorize an email or refund. The original hosted-only and six-mail trial records remain intact.

Local verification from the repository root:

```powershell
python -B -m unittest discover -s scripts/validation/feature-trial -p test_sales_order_trial.py -v
python -I -B scripts/validation/feature-trial/sales_order_trial.py dry
```

The [10 guard tests](../../scripts/validation/feature-trial/test_sales_order_trial.py) cover foreign order/kind/amount/fingerprint/recipient, receipt substitution, callback failure, consumed reservations on replay, unknown submission, approved cleanup and the free cap. The integrated Windows dry run exercised the ordinary Spring payment and outbox services in an encrypted disposable H2 database, the authenticated loopback SMTP relay and the native SENS template validator. The candidate's dry provider simulated Toss and SENS did not submit externally. WI010 independently reproduced the complete dry path on bundle `f5afad887b2e1d54525e075f5b6859fce2bfbdbeb43fab565938bbbc8c927940`. The SENS protected credential and pinned routing files exist. No provider credential was opened in this check.

From an operator TTY in the project root, run `python -I -B scripts/validation/feature-trial/sales_order_trial.py start --no-browser --review-sha256 <same-order-reviewed-digest> --usage-date <current-KST-date> --month-used <observed-month-total>`. Populate the process-only public TEST client and approved client/secret fingerprints through the existing merchant route. A matching clipboard secret is consumed in memory or a masked prompt is offered. Open the printed loopback URL for the card-holder step. `recover` reconciles a consumed attempt without charging again. `cleanup` can handle the known order without mail credentials, today's usage input or binding an SMTP port. The private `wi009-sales-order-20261202/order.claim` binds the application order for MA's subsequent Gmail verification. Preserve the database and markers on unknown outcomes.

A separate restart check exposed a schema difference in the first local H2 image. Creating the MySQL-declared TEXT column produced VARCHAR, while Hibernate expected CLOB on reopening the application database. The fixture now aligns this empty column when creating its isolated H2 database. The dry procedure closes the first JVM at PREPARED and checks that the next JVM recovers the same encrypted database, order and customer before confirmation. A successful first-process-only dry run does not establish restart behavior. Production schema and the sealed application JAR were untouched.

The final same-order source bundle SHA-256 is `8e98e67ce37d2cc9034d760d011ea962d99cb0b5842a6a5fcb7af3ea7d04352a`. The synthetic provider retains order-specific markers in the disposable dry directory so that independent JVMs can reconcile synthetic provider outcomes. In a five-JVM rehearsal WI010 checked PREPARED, GRANTED, DISPATCHED, and CLEANED across process boundaries. The recovered order and success fingerprint were stable, one authenticated SMTP submission was accepted, and reopening after cleanup produced no new financial or mail effect.

An additional author dry run on the final digest stopped at the exclusive SMTP bind because the operator's actual same-order process already owned port 19125. This attempt submitted nothing; RE left the operator process intact. WI010's independent five-JVM result above applies to the final digest.

## December 2 KST · operator-confirmed same-order acceptance

MA observed the actual designated merchant TEST run on reviewed bundle `8e98e67ce37d2cc9034d760d011ea962d99cb0b5842a6a5fcb7af3ea7d04352a` exit with code 0. The hosted authentication returned. The isolated sales application confirmed its paid KRW 1,000 order and the buyer's active grant, then accepted that order's single success notice. MA verified the refund and key-deletion reservations and the `cleaned.ok` completion marker. The application confirmed the full reversal of the matched order and retirement of its billing key.

MA used the authenticated connector for the designated Gmail inbox. Exactly one INBOX message matched the specified sender, recipient and order. Its full body contained the same order number and KRW 1,000 amount. The prior six synthetic messages were a separate acceptance on December 1. Cleanup of the different key from the December 1 card-number API trial remains unconfirmed.

Before the new submission, MA measured 16 SENS send rows with 16 total recipients since December 1 at 00:00 KST. Adding this single submission gives a projected monthly total of 17, within the verified 1,000-recipient free allowance. The final invoice was not observed. RE recorded MA's observations without accessing private identifiers or repeating any provider, payment or mail operation.
