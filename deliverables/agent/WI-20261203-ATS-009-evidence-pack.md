# WI-20261203-ATS-009 · One pilot-scale online capture

## Offline review

The [handoff](WI-20261203-ATS-009-handoff.md) binds one online attempt to the existing internal repository, a 12 decimal GB working allowance and preservation of the historical six snapshots. The operator owns native preflight and final observations. KRW 5,000 is a suggested notification point. One 12 GB-month of additional storage at KRW 20/GB-month plus 10% VAT would be KRW 264. This is an incremental scenario; duration, actual storage growth, billed usage and invoice remain distinct.

- `online_capture.verify_proofs` requires current host/boot/repository identity, exact prior snapshot read, repository privacy, writer and release fencing, and attempt-bound costs including source, dump, metadata and retrieval. Receipt of a repository directory listing alone cannot certify an exact snapshot data read.
- `live_service_capture` imposes a 1,800-second maximum authority window even when source and retrieval limits are raised. The estimates in [WI008](WI-20261203-ATS-008-evidence-pack.md) cover idealized transfer. Every selected file is verified via a separate restic dump; metadata, cache misses, pack reads, helper and hash time add overhead. Full logical readback is not a wire-byte observation.
- Native `OnlineCapture.files` covers references in the frozen application manifest, the release, approved settings, logical DB dump and control manifests. The inventory of 41 additional media files is a sizing input. Confirm source-to-manifest membership before claiming coverage for these files. Preserve originals and all unknown/supplemental files.
- An incomplete/unknown transfer can create repository objects before a complete verified receipt is available. Preserve the capture, attachment and storage ledgers. Reconcile the exact run and snapshot before retrying. A finite scheduler, pruning and same-host source shutdown are outside the authorized operation.
- The native isolated restore cap is 288 MiB and same-host restoration requires the source to be stopped. Prior small-snapshot restoration and individual member hash verification cannot establish non-disruptive full-corpus restore capability.

## Receipt adapter regression

Source review found the capture command accepts a 32-digit lowercase hex run ID and serializes the UUID with hyphens as the capture ID. `online_monitor_evidence.released_capture` now requires both native representations for the same UUID. Regression fixtures include a same-text but nonnative run ID that previously passed an artificial fixture. On Windows, `python -B -m unittest test_online_monitor_evidence test_status_transfer test_monitor_runner` from `scripts/deployment/backup` passed all 24 tests. This change does not authorize or initiate capture.

## Native outcome

### Prelaunch independent review

The WI009 scenario branch ties the 12 decimal GB logical allowance, the 30-day KRW 264 estimate, the actual internal REST endpoint and December proof time to the exact config/approval/previous-state hashes. This reference month does not stop billing retained objects after day 30. The old hard-limit cost path remains distinct. During review the assembler initially copied target identities from the configuration without comparing independent observations; require repository, host and boot identity agreement. Check the installed module and assembler bytes against the reviewed bundle. Per-run claims protect one supplied UUID. The operator also needs one durable WI009 UUID to avoid a second approval if a connection fails. On Windows `python -B -m unittest test_online_cost_independent test_live_service_capture test_online_capture` passed 47 tests, with no host or provider action.

### Native attempt and subsequent read-only measurements

The single-use VPS helper entry was consumed. The outer operation and inner capture reported HOLD. No verified completion receipt was observed. The post-attempt repository inspection reported six snapshots, 29 objects, 70,491,688 bytes and zero restic locks. The snapshot count, object count and byte total matched the baseline. The app and DB invocation identifiers matched their pre-attempt values. Service process continuity and repository lock count do not establish application write-admission state.

The bridge's follow-up native inspection identified `GROUP_MEMORY_PRESSURE` after `PINNED` and before `TRANSFER`. The database dump and file reference manifest had been created. The helper had no remaining main or control PID and its cgroup had disappeared, so detailed pressure counters and the contributing memory components were unavailable. No new snapshot, restore, or incremental comparison followed. The six existing restore points and both HOLD records were retained.

The public catalog returned 20 published tracks; a one-byte audio range request returned HTTP 206. The native guard permits ordinary new writes in the pinned state, but changes to or deletion of the pinned paths are deferred. Of 952 reference entries, 460 existing paths were pinned. A new FREEZE remains blocked. No production write regression was performed. The implementation has no verified abandonment path after SEAL without a verified receipt; do not clear these pins or replay the helper. No deployment or retry was performed, and the work PC's existing TCP22 firewall rule was retained.

The preceding test counts describe Windows local execution. The release-staging and privilege exceptions, permitted source reads and exact source bundle used by the remote helper must be confirmed against its own invocation evidence. Local guard tests do not diagnose the native HOLD.

The user selected Windows monitoring during the friends pilot and requires an external continuously available monitor before sales. Retain all six existing restore points. Monitor and notify the operator of monthly cost increases; KRW 5,000 remains a proposed notification threshold rather than an approved monthly stop or provider invoice. No production monitoring activation is implied by these decisions.
