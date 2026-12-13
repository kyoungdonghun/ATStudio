# B2 Windows receipt adapter

[Scope](../../../../deliverables/user/REQ-20261212-ATS-008.md) · [WI038 evidence](../../../../deliverables/agent/WI-20261212-ATS-038-evidence-pack.md)

The adapter runs one finite observation pass. It never enrolls, registers a task,
chooses a start date, opens a connection or contacts a provider on its own.
Run the synthetic suite from the repository root with the original WI031 ZIP.

```powershell
python -I -B -m unittest discover -s scripts/deployment/backup/b2_pc -p test_adapter.py -v
```

## Integration contract

Use a trusted interpreter with the reviewed `scripts/deployment/backup` directory
on its import path. The host owns the database connection and must serialize
polls. The following snippet assumes independently supplied dependencies.

```python
from b2_pc.adapter import Enrollment, Monitor

monitor = Monitor(first_kst_date, Enrollment(policy_id, verification_key),
                  private_db, authenticated_get)
changes = monitor.poll(now_unix_seconds)
report = monitor.summary()
status = monitor.verify_received(observed_date, independently_retrieved_bytes)
```

- Bind the exact first KST date, starting no earlier than December 13, 2026.
  The policy is `ats-pilot-YYYYMMDD`. Use a fresh 32-byte HMAC key and separate
  B2 HTTPS credentials. The credential owner must verify provenance and freshness.
  The adapter validates the policy and database key binding. It cannot establish
  the origin of caller-supplied key bytes.
- Use `:memory:` for tests. A future persistent database requires a protected
  `daily-monitor-YYYYMMDD/monitor.sqlite` and a default Python SQLite connection
  with no other transaction or attached database. The owner verifies Windows
  custody and ACLs before opening any file. Preserve any partial journal on error.
- The GET callback receives an exact origin path under
  `/.well-known/atstudio-backup-pilot/ats-pilot-YYYYMMDD/` and returns
  `(http_status, raw_bytes)`. Provide a separately reviewed authenticated client
  with fixed TLS origin, no redirects, a timeout and a 32,769-byte read cap.
  The accepted packet is at most 32,768 bytes. Only the exact probe
  `ATSMON2 ats-pilot-YYYYMMDD` followed by one LF permits packet requests.
- Publication must be between 03:00 and 03:30 KST inclusive and capture before
  03:29. Polling starts at 03:35. A late read can recover an older date if the
  signed timestamps match its own window. Retry unresolved dates hourly up to
  eight observations per date. Preserve the first alert reason. A signed failure
  ends that date immediately.
- With no sender, each alert is `LOCAL_ONLY`. After separate approval a host may
  supply `submit(policy, day, reason)` as a keyword argument. It must implement
  current routing, spending and authority checks. Only literal `True` records
  `ACCEPTED`. An exception or any other result leaves `SUBMISSION_UNCERTAIN`.
  Attempts are claimed before submission. No alert is automatically resubmitted,
  including a previously local-only alert.
- `finished()` means all seven dates reached a terminal outcome. Check
  `summary()["verified"]`, `hold`, `days` and `alerts` separately. The read-only
  `verify_received` comparison requires an accepted slot and identical bytes.
  On conflict, missing evidence, uncertain delivery or a storage error, preserve
  all evidence and reconcile independently. A valid PC packet alone proves
  neither repository inventory, restore readiness nor external mail delivery.
