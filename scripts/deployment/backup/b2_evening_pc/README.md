# B2 evening PC integration

[WI046 review](../../../../deliverables/agent/WI-20261212-ATS-046-evidence-pack.md) · [Approved local scope](../../../../deliverables/user/REQ-20261212-ATS-010.md) · [Original WI042](../../../../deliverables/agent/WI-20261212-ATS-042-evidence-pack.md)

This is an inert library and disabled preview. The example starts on December 29, 2026 KST and crosses a year boundary. It supplies no live date, scheduler entry, permission or enrollment.

## Reproduce locally

Use a trusted Windows checkout with the reviewed WI031, WI038 and WI041 inputs, Python 3.14.3 and the pinned Git for Windows OpenSSL. The fixture generates temporary Ed25519 keys under the WI046 build directory and removes that disposable fixture when done. No operational keys are needed.

```powershell
$lab = 'scripts/deployment/backup/b2_evening_pc'
python -I -S -B "$lab/prepare.py" --first 2026-12-29 --check
python -I -S -B -m unittest discover -s $lab -p "test_*.py" -v
```

For a first build into a fresh directory omit `--check`. The builder refuses existing targets. Hold on drift and preserve partial evidence. Compare the ZIP and preview with the independent WI046 evidence. The ZIP holds four library modules and a custody manifest. The private base module supplies the WI038-derived calendar, packet checks and reporting. Use only the public evening monitor for polling and persistence. Its dependencies remain in the reviewed backup directory. The archive has no stand-alone entry point. Do not add the signer or worker ZIP to the PC interpreter.

## Handoff contract

After verifying custody, place the PC ZIP then the reviewed backup directory on the library search path. Supply the exact first date, approval, source, repository and Ed25519 public-key pins independently. The REQ and WI numbers must be positive. Their valid calendar dates must fall in order from December 13, 2026 through the first KST date. A valid format does not grant authority. The following example assumes already provisioned journals. The caller owns every connection, transport and approval.

```python
from evening_transfer import Handoff, Policy
from evening_transport import AlertRoute, ReceiptReader
from evening_monitor import Enrollment, Monitor

policy = Policy(first, approval_ref, repository_id, source_pin, public_key_pin)
handoff = Handoff(policy, handoff_db, clock=unix_time, issue=isolated_signer,
                  verify=verify_ed25519, deposit=deliver_once, readback=read_pair)
reader = ReceiptReader(first, policy.name, fresh_password, connect=trusted_https_client)
monitor = Monitor(first, Enrollment(policy.name, fresh_hmac_key), monitor_db, reader)
```

- The host must enforce independently authorized dates, custody and mutually authenticated channels. Validate the protected `b2-evening-monitor-YYYYMMDD` directory before opening separate `handoff.sqlite` and `monitor.sqlite` connections. Use default Python SQLite transaction mode, one writer, no attachments and fresh credentials. Confirm key provenance separately. No private key or erasure ledger belongs on the PC transport.
- A separately approved one-time enrollment must create fresh, exclusive files and pass `initialize=True` to each constructor once. Routine tasks must reopen the existing files in read/write mode without creation and omit that flag. Never recreate, reset or migrate a missing, uncertain or WI042 journal automatically. In-memory journals are for synthetic tests only. Keep independent custody of journal continuity. A complete rollback to an older valid database cannot be detected locally.
- Call `handoff.deliver(day)` only during 22:51 inclusive to 23:00 exclusive KST. The independent signer must validate its mirror and replay its history before returning that day's exact JSON and detached signature as a byte tuple. The verification callback takes the public-key digest and those bytes. It must authenticate the pinned Ed25519 key and return literal True only on success.
- The recipient uses `ProtectedStore` with its approved private Linux witnesses directory, independent clock and verifier. The deposit callback takes a date and pair. Readback takes the date and returns the pair, or None only for an empty slot. Exclusive writes publish the signature last. No private ledger, SSH key, signing key or mail credentials cross this interface. For an uncertain result, `handoff.compare(day)` compares the retained commitment without changing its status. Never repeat issuance, overwrite, clear a claim or replay a missed window.
- The disabled preview has a separate 22:51 signer trigger on each of seven dates, a 23:35 monitor start, five-minute checking and a logon trigger. Both use pythonw.exe and no command shell. Verify the actual launcher, child visibility, time zone, power state and non-overlap independently before any registration. Any sign or handoff hold needs operator attention before the next capture.
- The HTTPS callback requires a trusted direct TLS client with hostname and certificate validation. It performs one bounded GET against the existing origin using a fresh policy-specific Basic credential. The preview contains eight additional exact nginx locations with an unresolved ACL placeholder. Verify the full effective site and real ACL separately. Never install this fragment directly.
- Call `monitor.poll(unix_time())` from the authorized observer. The signed packet, observation, first alert claim and journal HMAC commit together before any submission. A lost acknowledgment leaves the claim consumed. Use `monitor.verify_received(day, raw)` to compare an independently retrieved original. Only a complete report with seven verified dates, no pending alerts and reconciled inventory supports a successful observation. A terminal status alone can include failure.
- With no submit callback the monitor records LOCAL_ONLY. A separately approved sender can supply `submit=AlertRoute(first, clock=unix_time, authorized=check_policy_and_month, send=approved_sender)`. The sender accepts policy, date, reason code and claim fingerprint. Enforce actual cost and recipient authorization before any send. A denied month, exception or ambiguous result retains SUBMISSION_UNCERTAIN and blocks repeat attempts. This does not imply an external request occurred.
