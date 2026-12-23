# Sales recovery and trial cutover

**Planning only, 2026-12-23 KST. Keep sales, original downloads and LIVE closed.**
This runbook covers original steps ⑯ and ⑰ of [the roadmap](../../../deliverables/user/REQ-20261220-ATS-031.md).
[REQ003](../../../deliverables/user/REQ-20261223-ATS-003.md) limits this work to a local exercise. See the [original rehearsal](../../../deliverables/agent/WI-20261223-ATS-027-evidence-pack.md) and its [independent review](../../../deliverables/agent/WI-20261223-ATS-031-evidence-pack.md).

## Current B2 checkpoint

The [operator review](../../../deliverables/agent/WI-20261223-ATS-016-evidence-pack.md) matched 28 stored object hashes over December 13–15 and 19. The 16–18 attempts failed and remain exhausted. December 20–22 had no receipts. The later [MA scheduling check](../../../deliverables/agent/WI-20261223-ATS-023-evidence-pack.md) at 16:50–16:56 KST supersedes the earlier schedule observation only. December 23 at 23:00 was the sole future run. Its result is unknown in this record.

The existing PC task needs the PC awake, signed in and online 22:51–23:50 KST. The PC polls and signs. The server owns capture. After 23:40 compare the signed receipt and inventory, allowing for the final 23:45 trigger. Classify any missing final evidence at cutoff as unresolved. Retain faults, claims and the last good point. No ad hoc rerun. Keep the existing 12 GB cap and January 22 retention review. No deletion, additional date or standing sales coverage follows from this reservation.

## Future operating agreement

Before installing anything, record the service owner, alternate on-call, independent observer operator, recovery custodian, financial reviewer and client decision owner. Agree the approved region and access, schedule and timezone, missed-run deadline, escalation channel and acknowledgement deadline, retention and deletion holds, key custody, storage/egress and monitoring cost caps, recovery point and recovery time targets. Record the approved release, migration window, rollback authority, traffic ceilings and abort thresholds. Leave an unset limit pending.

1. **Backup operator** assigns one writer and one immutable run identity per slot. Measure current usage, peak staging space and projected storage plus retrieval against the caps before admission. Record source release and DB identity, consistent capture boundary, DB dump, public and private trees, control records, sequences, rights and recording versions, outstanding effects, independent exclusion head and manifest digests. Keep protected keys separate. Verify release of capture locks and service health even on failure.
2. **Observer** uses a separately administered always-on host, clock and read-only inventory access outside the application and PC failure domains. Independently enumerate expected dates, including the final date. Correlate run, repository, snapshot, receipt and all manifest hashes against worker completion, lock release, stored bytes and timely observer receipt. A successful worker exit alone is insufficient. Check observer heartbeat from a second channel so observer silence itself pages the alternate. Verify application reachability, certificate expiry, capacity, queue age and overdue financial reconciliation against the agreed limits.
3. **On-call** records the original failure, independent receipt and human acknowledgement separately. Persist the event reservation outside the sender before notification. An ACK without a matching receipt or a missing local journal stays unresolved. Check receiver evidence read-only. Escalate through the agreed alternate with the same incident reference and preserve the claim. Never regenerate a lost authority, overwrite a failure with late success or retry an uncertain submission.
4. **Recovery custodian** retrieves the last complete point in isolation, proves separate key recovery and compares dump, schema, rows, sequences, media and rights with the signed manifest. Reapply later exclusions before serving any data. Compare launch identity, outstanding effects and independent payment records. Keep jobs, credentials for outgoing services, routes and writes fenced. Require independent replacement approval before startup. Test authorized and denied reads, restart and failback under agreed load. Measure incident-to-last-recoverable-write gap and incident-to-restored-service time separately. Record any unaccounted transactions even within the time target.

Use one restricted record per slot with scheduled and actual times, identity digests, capture/release/receipt times, inventory count and bytes, last good point, failure and incident reference, claim, receipt and human response times, reviewer and disposition. Never paste secrets, personal records or provider payloads into reports. Require seven consecutive real daily outcomes with timely evidence, plus witnessed missing-run and observer-outage alerts and recovery within agreed targets. Preserve every failed day. Restart the qualifying window after a gap. Separate planned alert drills from actual successful daily captures.

## Trial closure and return decisions

| Decision point | Required comparison and action under separate authorization |
| --- | --- |
| Before freeze | Client signs dates, notification and service end, rights and channel duties, withdrawal and refund handling, retention and erasure by record type including inquiries, files and stored copies. Confirm sales eligibility, terms, consent evidence and separate integration acceptance. Preserve existing access restrictions. |
| Freeze | Fence all writers, jobs and financial submissions. Account for callbacks and in-flight requests in a durable authorized queue. Capture a consistent checkpoint and independent high-water marks. Record user and role counts, PK ranges, orders, registrations, approvals, currency, refunds, settlements, entitlements, consents, licenses, files, exclusions and unresolved claims. Compare by identity and owner, amount, status and period as well as totals. |
| Immediately before closure | Compare fresh source, provider, exclusion log and object evidence to the frozen review. Include new or delayed orders, withdrawal requests and charge reversals. Even two agreeing sources that changed since review invalidate the decision. Hold, classify and obtain a new reviewed baseline. Keep the original evidence. |
| After closure, before transfer | Verify exclusions against independent history and prove removal in the candidate and its media. Follow approved retention separately. Compare all retained and excluded tables, files, rights, plans, counters, next IDs and retired sessions against the approved projection. Reserve transfer once, verify the destination is unused, then recheck both sides and launch identity after commit before issuing any receipt. Keep traffic closed. |
| Before return | Re-read both sides and independent records again. Before irreversible changes, only the confirmed unchanged source is eligible for a separately approved return. After erasure, use only a reconciled sanitized copy. Never restore the old trial identities. A missing receipt after commit consumes the claim until independently resolved. |
| New activity or disagreement | Keep both writers fenced. Preserve the new transactions, callbacks, erasures and supporting files. Reconcile deltas to the last common checkpoint, including provider-only transactions. Prefer a reviewed forward recovery when destination activity exists. No automatic switchback, replay, second charge, refund or deletion. Obtain fresh recovery approval and verify one writer before any eventual reopening. |

## Local exercise

From the repository root on Windows with Python 3.14, run

~~~powershell
python -I -S -B scripts/validation/sales_readiness.py
python -I -S -B scripts/validation/test_sales_readiness.py -v
~~~

The exercise uses seven January 2000 slots at 23:00 KST, evidence by +30 minutes and observer evidence at +35 to +40 minutes. These are fixture deadlines only. The two checks compare separate pre-close and post-erasure examples. The original and stream must match the reviewed snapshot byte for byte. The destination must be empty before closure. The return candidate must contain exactly the two retained files after erasure. These examples assume no other retained files and perform no transfer, restore, switch or scheduling.

A complete simulated reply requires an intact sender journal and a matching receiver record for every alert. With zero alerts there is no delivery evidence. Even complete replies leave a failed week on hold. No human acknowledgement is simulated. The separate temporary files share one machine. The model assumes a trusted reservation store and cannot detect rollback of that store to an earlier authorized image. A fresh exercise is a new simulation. See the [Java/MySQL closure review](../../../deliverables/agent/WI-20261223-ATS-011-evidence-pack.md) for a different, executable closure scenario.
