# WI-20261201-ATS-007 · Durable sales mail

Evidence owner: delivery engineer. Verified on 2026-12-01 KST in the shared Windows ATStudio worktree at base `main`, `1e08b9b7b0008605e427ff79467720986a32c116`. Changes are local. The root agent owns integrated acceptance under WI010.

## Scope and implementation

- `BillingMailEvent`, `BillingMailOutbox`, `BillingMailNotice` and `BillingMailNoticeRepository` implement transactional capture, account/kind/occurrence fingerprint uniqueness and persistent pending/claimed/terminal states. An insert uses the business transaction's datasource. Duplicate-key handling is scoped to that statement. MySQL and H2 support statement-level duplicate rejection.
- `BillingMailDispatcher` resolves member routing from the persisted owner and commits the claim before SMTP. Dispatch rejects non-loopback SMTP and requires the configured client Gmail. Deleted members and obsolete reminders are suppressed. SMTP acknowledgements indicate relay acceptance. The scheduler does not select interrupted or uncertain claims.
- `PaymentReconciliationIncidentService` emits the operator-only event for opted-in reconciliation. The alert contains the internal incident number and a fixed instruction. Its configured recipient and independently pinned relay hash are checked separately. Legacy mode preserves the existing incident path.
- `deploy/single-vps/restricted-mail/relay.py`, `scripts/validation/feature-trial/SalesMailSubmit.java` and the common submission helper verify the typed template and enforce existing budget, recipient, restart and uncertainty guards. The sales policy requires explicit billing activation. Account mail remains the default. The new application does not receive SENS credentials.
- `src/main/resources/schema.sql` and `scripts/database/manual-wi007-billing-mail.sql` contain the same additive table. The disposable source guard now expects 44 tables. The old observed MySQL manifest stays historical and the current fresh MySQL manifest stays unrecorded.

## Local tests

| Reproduction from workspace root | Observation |
|---|---|
| `python -B scripts/validation/feature-trial/test_billing_relay.py --journey` | Final run at 23:08 KST passed 25/25 in four JUnit suites: outbox 6, full relay journey 1, reconciliation incident 9, recurring command 9. Real cancellation transaction committed on H2, produced one pending notice, then the real dispatcher reached authenticated JavaMail SMTP, Python SalesRelay and the freshly compiled native validator. The provider substitute received one kind-15 submission after two polls and SQLite showed one acceptance. No external sends. |
| `gradlew.bat test --tests "*BillingMailOutboxIntegrationTest"` | Covers rollback, concurrent duplicate insert, two recipients, send outside the transaction, interruption, unknown outcome, withdrawn member, operator routing and D-3 state. A replacement worker polled existing claims. Independent review identified that a valid schedule restored after suppression could be lost. Same-fingerprint capture now re-arms only SUPPRESSED reminders whose current owner, date and terms match. The regression checks stale replay, restoration and duplicate capture after acceptance. |
| `python -B scripts/validation/feature-trial/test_billing_relay.py` | Three tests passed. Seven member templates and one operator template passed dry native verification. Real temporary SQLite files retained accepted, uncertain and attempting reservations across relay instances. Off-policy member/operator, unapproved type, altered HTML and over-budget submissions were blocked. Fake submitter only. First run completed assertions but Windows retained a fixture SQLite handle during cleanup. Explicit close corrected the fixture and all three tests passed. |
| Existing `test_automatic_mail.PolicyTests` with `SensTrialSubmit.java`, `SalesMailSubmit.java`, `DomainTrialSend.java` freshly compiled into a temporary directory, bound to `test_automatic_mail.CLASSES` | Three tests passed. Account template and nickname validation, sales cap, duplicate and unknown outcomes and SMTP authentication remained effective. |
| `pwsh -NoProfile -File scripts/database/test-bootstrap-guards.ps1` | All 26 source/preflight guard checks passed. No MySQL connection or DDL execution. |

Baseline and controls: approved REQ-20261201-ATS-004, WI007 handoff, WI004 and WI006 account-mail summaries, four Tier 0 standards and the security policy. Earlier account receipts concern the prior native trial. No deadline, inbox or production uptime claims are derived from mock receipts.

## Limits and rollback

Keep the application and relay activation switches off until the separate release decision. For a controlled stop, disable billing dispatch; outstanding rows stay in the database. Preserve both ledgers when reconciling an interrupted or uncertain attempt. Switching off capture restores the pre-existing configured member failure/operator paths. The additive table can remain when rolling back code. Public release still needs target schema review and application, host configuration, private contacts, quota, and subject-specific provider/inbox evidence. No commit, production DB migration or application deployment occurred under WI007.
