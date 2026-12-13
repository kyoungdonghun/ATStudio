# B2 finite backup worker

The [WI031 candidate](../../../../deliverables/agent/WI-20261212-ATS-031-evidence-pack.md) incorporates the [worker](../../../../deliverables/agent/WI-20261212-ATS-028-evidence-pack.md), [observation and signer](../../../../deliverables/agent/WI-20261212-ATS-029-evidence-pack.md) and [receipt](../../../../deliverables/agent/WI-20261212-ATS-030-evidence-pack.md) fixes. **Unarmed, local validation only.** Keep the historical WI025 ZIP and previous pilot records unchanged. No deployment, schedule, enrollment or cost decision follows from a successful build.

## Local reproduction from repository root

```powershell
$out = 'build/WI-20261212-ATS-031'
if (-not (Test-Path -LiteralPath $out)) { New-Item -ItemType Directory -Path $out }
python -I -B scripts/deployment/backup/b2_native/package.py "$out/b2-daily.zip"
python -I -B -m unittest discover -s scripts/deployment/backup/b2_native -p 'test_b2_*.py' -v
```

The packager refuses conflicting output. Compare both SHA-256 values with the WI031 record independently. Review changed sources and use a fresh output path. The flat ZIP contains 21 Python files and custody.json. The only native entry points are b2_job.py for the worker and daily_watch.py for its isolated supervisor. Do not launch the source tree directly. Keep b2_witness.py and its private key off the worker.

## Future commissioning contract

This section documents prerequisites. No installer, enrollment, automatic arm operation, production credentials, usable key or approved price is included.

- Require a new approved release and finite cost decision. Recheck exact repository, retained points, available capacity, internal endpoint and route, pricing, dates, read and storage costs, source release, database and protected files. The 12,000,000,000-byte logical per-attempt bound and seven opportunities do not cap actual provider billing or all wire traffic. Retrieval is limited to 11,990,000,000 logical file bytes. The 16 MiB dump cap and SQL model also apply before SEAL. MySQL flags, actual schema, parser coverage, resources and allowed 60-second launch grace need measurement before commissioning.
- Root-owned, non-writable-by-others capsule under /usr/local/lib/atstudio-b2-daily only, no cache, extra files or symlinks. Preserve executable mode on online_capture.py. Pin the system Python, OpenSSL, systemctl, restic and MySQL tools. Verify installed Python includes trusted boto3 and botocore under isolated mode. Check cgroup v2, systemd OpenFile and memory.reclaim support, effective source masks, egress denial, DNS and the approved exact service addresses. Validate that the app and database are stable singletons. Require protected independent backups of erasure authority and current witness delivery before every window.
- Private base /var/lib/atstudio-b2-daily contains commission, state, cache_dir, temp_dir, work_dir, inputs and witnesses. Use new private root-owned directories. Initialize state/live-service-ledger and state/online-scheduled-ledger as empty 0700 directories. Separately preserve the prior full evidence and reconcile any uncertain outcomes first. Only seed state/online-state.json with an independently verified, byte-identical, single-link copy of the actual last COMPLETE online state pinned by predecessor_sha256. Never point this service at an old ledger or initialize from an empty state. The preflight consumes inputs/YYYY-MM-DD.json exclusively before remote reads. Each invocation stores fresh proofs beside its immutable inputs.
- Plan a quiet period for the protected ledger, cleanup, uploads and audio work through publication. Coordinate administrator changes under the shared operations lock. Require an open trial, matching erasure head, no closing or excluded member, no pending cleanup, no pending or claimed audio work and only DONE storage mutations. Even FAILED mutations can reference files and block admission. The checks sample live state and inspect the dump. They do not impose a global write lock. Reconcile any backlog separately without editing records to force admission.
- Confirm the exact 52 InnoDB base tables, release and configuration against the approved B2 target. Verify the Java bridge and continuity directory are bound to the right media roots. Rehearse the checksummed EMPTY, FROZEN, PINNED and final EMPTY states, sealed dump and manifest, exact file pins and matching Java release receipt. Any uncertain prior capture requires reconciliation.

### Units and timing

Only use the bytes returned by b2_units.render for the approved first day and effective processes. The earlier [successor planning timer](../successor/plan.py) names the old atstudio-daily-backup.service and arm path. Never install that preview for B2. The prior seven-day pilot has expired. Align the fresh calendar, policy ID, PC dates and proxy routes. Preserve prior routes and artifacts.

| Dedicated unit | Required role |
| --- | --- |
| atstudio-b2-daily-backup.timer | Seven dates at 03:00 Asia/Seoul, no catch-up or automatic enablement |
| atstudio-b2-daily-backup.service | Timer-triggered root worker with the approved InvocationID and 1,800-second maximum |
| atstudio-b2-daily-cache.service | Dynamic user with a scoped memory.reclaim descriptor, matching handshake and fresh heartbeat |

All three require /etc/atstudio/backup-b2-daily/armed.json. Verify their loaded fragments and properties on the target with no pending reload or drop-ins. Measure the 60-second start grace including source observations and storage reads. Confirm sufficient headroom before freezing, including the 1,650-second budget at the configured transfer rates. Successful online completion must precede 03:29 KST and receipt publication must occur by 03:30 KST. Time estimates and two anonymous object denial samples cannot establish service performance or repository-wide privacy.

### Separate erasure witness

- Commission a different Linux machine with a trusted, root-controlled code tree. Keep b2_native/b2_witness.py and b2_native/b2_observe.py together. Pin the original backup_protocol, backup_runtime, online_capture, outer_recovery, scheduled_dispatch, live_service_capture, online_restore and pilot_capture_inputs Python files one directory above them. Verify all ten sources independently. The signer requires an isolated root Python process with -I -B, no optimization and no script arguments. No installer or transfer service is supplied.
- Under /var/lib/atstudio-independent-witness protect policy.json, ed25519.key, witness.pem, latest.ledger, archive/initial.ledger, archive/ and out/. Use root-private single-link files. Pin approval_ref, first_day, repository_id, the source machine_sha256, initial_sha256, signer_openssl_sha256 and witness_public_key_sha256 in policy.json. Validate the mirror independently and keep prior dated ledgers, JSON records and detached signatures for prefix replay. Preserve interrupted issuance for reconciliation.
- Issue only between 02:51 inclusive and 03:00 exclusive KST on each authorized date. After WITNESS_READY deliver only that day's verified out/YYYY-MM-DD.json and .json.sig pair into the worker's private witnesses/ directory. Keep the age at most 2,400 seconds through publication and check clock alignment. WITNESS_HOLD requires investigation. Keep the single-link app-owned 0600 source exclusion ledger outside the captured roots, bridge and worker base. Rehearse locking with the actual Java writer.

### Receipt custody

Use a fresh 32-byte HMAC key in /etc/atstudio/backup-b2-daily/hmac.key, distinct from the independent witness key. Require separate PC enrollment and a restricted setgid /var/lib/atstudio-daily-receipts/ats-pilot-YYYYMMDD spool. Its probe contains `ATSMON2 ats-pilot-YYYYMMDD` with one LF. Restrict proxy access to the probe and exact dated packets. Test authentication, denials, actual PC observation and failure alerts separately.

Retain the entire private inputs/ tree including the consumed date, invocation directory, six assembled records, four proof files and observation evidence. Preserve both ledgers, online-state.json, state/b2-YYYY-MM-DD.json and its 32-byte .seal alongside the exact dated spool history. The private HMAC binds state, packet and ledger evidence under the same receipt key. Protect this key and all private files together. Only the minimal authenticated packet goes to the PC. Separate file creations can be interrupted. Never reconstruct a missing seal or overwrite an existing packet.

## Approval inputs

All seven commission files are regular root-private files, with no shared links. The arm marker pins the SHA-256 of each file. Use canonical JSON for records and validate input provenance separately.

1. config.json follows backup_protocol.validate_config and online_capture.validate_online. Use a fresh online v2 recovery_gate, the actual machine and boot pins, exact 52 B2_TABLES, /opt/atstudio/releases/20261212-b2-test/app.jar, verified release link, service identities, new runtime paths, existing shared operations lock, exact source ownership, device numbers and protected credential references. Set daily_source_baseline to the absolute source-baseline.json path and its sha256. The worker derives the hook and module hashes and regenerates the four proof descriptors for each run. Keep limits within b2_checks.MAXIMUMS and both cost fields equal to the new per-attempt estimate. Confirm the time admission assumption at the selected rate limits.
2. source-baseline.json has version 1, machine_sha256, boot_sha256 and services.app and services.db as validated by live_service_capture.baseline_services. Establish independently with privileged observations of the actual B2 processes.
3. storage-baseline.json contains original_snapshots with exactly 14 unique trusted full IDs and prior_snapshot_id identifying the last good point. Only the worker derives completed_snapshots from signed, replayed history. Reconcile drift before accepting a new baseline.
4. authority.json follows b2_checks.authorize. Supply a new REQ/WI approval_ref, operation B2_SEVEN_DAILY_CAPTURES, first_day in ISO format, issued_at within seven days before the first 03:00 KST window, expires_at exactly 03:30 KST on the seventh date, attempts 7, bytes_per_attempt 12000000000, positive integer estimate_krw, terms_sha256, witness_public_key_sha256, openssl_sha256, predecessor_sha256, trial_ledger and egress list. Explicit decisions cover capture_authorized, cost_authorized, freeze_accepted, internal_transfer_free and retention_accepted. The cost model assumes a 30-day reference period. Refresh the decision if terms or timelines change.
5. terms-evidence.md carries the reviewed price and route evidence.
6. witness.pem contains only the independent Ed25519 public key.
7. unit-pins.json maps the three b2_units.render(config, services, first_date, egress) filenames to their exact rendered byte hashes. The renderer only returns bytes. Pin host addresses as /32 or /128. Verify all contents and effective sandboxing, prohibit conflicting overrides and preserve the separated B2 names. Rendered units live under /etc/systemd/system only after independent authorization. The timer has seven KST dates, no catch-up and no install section.

A separately authorized operator must independently compare b2_job.material() with approved external evidence before provisioning /etc/atstudio/backup-b2-daily/armed.json. Its exact required fields are operation ARM_B2_DAILY, custody_sha256, policy_sha256, files and approval_ref. The function only computes a proposed subject. A matching digest cannot prove a human granted authority. No runtime switch issues it. Do not use test fixtures to provision an arm or signer.

## Outcomes

- B2_RELEASE_AND_RECEIPT requires the worker to finish dispatch and export. Verify the PC received the exact dated result separately. A successful release still carries restore_verified=false. Require a separate isolated restore with current erasure evidence before reopening service.
- B2_HOLD can occur before publication. A fully evidenced failed dispatch can yield a signed DISPATCH_FAILED packet. A missing result, invalid signature, stale observation, conflicting history, uncertain release or interrupted claim also requires a hold. Preserve all state, stop further scheduling and reconcile offline. Never remove a claim, replay a missed date or silently substitute a recovery point.
