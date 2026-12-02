# WI-20261201-ATS-006 | Isolated sales request driver

Parent [REQ-20261201-ATS-003](../user/REQ-20261201-ATS-003.md); [handoff](WI-20261201-ATS-006-handoff.md). Local owner RE/QA, 2026-12-01. Inputs include WI003 fixture, WI004/005 contracts, security policy and Tier 0 standards referenced by the handoff.

The [request driver](../../deploy/single-vps/mail-trial/request_stage.py) reuses WI003's pinned JAR/H2 verification, recipient digest, HTTP client and read-only capabilities request. It checks the dedicated WI004 app and relay PID/socket ownership. [HTTP helper](../../deploy/single-vps/mail-trial/runtime.py) keeps its original 12-second default; stage submissions allow 95 seconds for the synchronous SMTP exchange. The sales candidate uses its own account database.

## Deployment owner

- Install the driver's reviewed bytes, runtime.py and mail_lifecycle.py together under root-owned /opt/atstudio/restricted-mail. Use the sibling WI004/005 preflight, credentials setup and budget check. The staged files must match local source. Keep the write endpoints inaccessible from the external trial frontend.
- Privately supply the single approved trial inbox on stdin or use the hidden terminal prompt. Run `sudo /usr/bin/python3 -B /opt/atstudio/restricted-mail/request_stage.py signup`; the secret initial site password is generated in process. Expect HTTP 201 and exactly one new provider acceptance. Wait at least 62 seconds after confirmation before running `resend` in place of `signup`; expect HTTP 204 and acceptance two. The operator should verify the replacement verification link before running `reset` for HTTP 200 and the third acceptance. The actual reset and sign-in are performed by the operator in the browser.
- The directory /var/lib/atstudio-restricted-mail-requests-WI006 holds exclusive pre-request claims and confirmed receipts with a systemd invocation ID and confirmation timestamp. It contains no address, message or password. Previous receipts and provider stages must both match before each new request. A missing response or inconsistent count consumes the claim and requires investigation. If the JVM restarts mid-test, inspect the still-persistent dedicated database and ledger before deciding recovery. Keep both ledgers after cleanup.
- Read-only diagnosis: `sudo /usr/bin/python3 -B /opt/atstudio/restricted-mail/relay.py status` and `systemctl is-active atstudio-restricted-mail-app atstudio-restricted-mail`. See WI004 for closure and rollback. Do not replay requests to diagnose.

## Reproduction

From the repository root on Windows, `python -B scripts/validation/feature-trial/test_mail_request_stage.py` passed six cases. Covered single successful run, cooldown, duplicate suppression, uncertain outcomes, source invocation change, ledger mismatch and real relay SQLite status schema. `python -B scripts/validation/feature-trial/test_mail_domain_runtime.py` passed two loopback/PID checks. Tests use synthetic inputs and no provider connection. This owner did not deploy, invoke live requests or verify inbox delivery.

## Operating-domain addendum, 2026-12-01 KST

The deployment owner observed the following for this automatic campaign on the restricted sales app. The enrollment ciphertext was root-owned with mode 0600. The application and relay services were active; an unauthenticated SMTP submission was refused with 530. The relay was enabled at boot. Host reboot recovery remains untested.

| Request | Application HTTP | SENS console result | Time (KST) |
| --- | --- | --- | --- |
| Signup verification | 201 | 발송성공 | 20:51:22 |
| Replacement verification | 204 | 발송성공 | 20:52:30 |
| Password reset | 200 | 발송성공 | 20:52:32 |

After signup the operator restarted the relay and checked that the ledger still held the first acceptance before requesting replacement verification. The public listening and login pages returned 200, the locked public signup route returned 404 and an unapproved source received 403 for the trial route. SSH remained restricted by source.

## Recipient confirmation and closure

For this automatic three-message campaign, the user reported completing email verification, password reset and sign-in with the new password. This confirmation was received for WI006 separately from the earlier operator-triggered WI003 trial.

The deployment owner unpublished the trial route and stopped the isolated application. The owner confirmed that port 19412 had no listener and the trial route returned HTTP 404. The existing public /tracks and /login routes returned HTTP 200; four operating services reported active. The mail sender remained enabled at boot and the ledger contained three accepted sends. This completes the designated-recipient validation. General signup and the broader sales rollout remain outside this release.
