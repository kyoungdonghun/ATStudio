# 11C Linux rehearsal

This package is for an approved, disposable synthetic test only. The release ID is `ats-local-11c-20261220`. Default application startup stays in TEST HOLD. The rehearsal deliberately selects RESTRICTED. Never install this archive as a site or supply customer data.

The WI045 supervisor must supply ATS_C_TRIAL_MOUNT from the newly created host scratch directory before binding it (decimal device:inode). Require mode 0700 owned by the trial UID in 58000-58999. Never derive this value from the guest or existing MySQL paths. Dispose of that scratch directory with the guest.

## Before any execution

1. Obtain authorization for the specific disposable Linux target, time window and resource budget. Keep production, scheduled backups, monitoring, ports, mounts and credentials outside this test. If sharing a host, first verify current free capacity and the next protected window. Defer if the test and cleanup could overlap a backup.
2. Use a trusted disposable guest or isolated namespaces with a dedicated unprivileged UID, private processes and mounts, zero permitted, ambient and effective capabilities, and only loopback with 127.0.0.1 up. Exclude inbound forwarding, external routes, host sockets, cloud metadata access, production volumes and environment secrets. The supervisor must confirm these independently and enforce memory, CPU, disk and wall time limits for the whole process group including detached processes. The guest probe cannot establish isolation from the host.
3. Pre-provision Python 3.10+, Java 17 with jdk.compiler, MySQL 8.0 client and server, FFmpeg with libmp3lame, and nginx 1.20+ in the 1.x series at the fixed paths in preflight.py. Require correct guest time, readable /proc, /sys and cgroup v2, no existing TCP listeners and unused 18083/18084. MySQL selects a private ephemeral TCP port. Confirm that the disposable image permits private MySQL storage, socket and logs in an empty disk-backed bind at /var/lib/mysql. On an incompatible AppArmor profile use a suitable test image. Never relax host policies or install dependencies during the trial.
4. Require 2 GiB memory headroom after visible cgroup maximum and high limits and 3 GiB free in a fresh private /tmp on disk after extraction. The probe accepts ext4, XFS, Btrfs or overlay. Check that any overlay upper layer is private and disk backed. Check quotas, hidden limits and shared host load separately. The thresholds are synthetic trial assumptions.
5. Verify the SHA-256 of `ats-local-11c-20261220-12c1.zip` against the independently retained WI-20261220-ATS-044 record **before extraction**. Reject any discrepancy. Use a fresh private directory with mode 0700 and keep it immutable for the duration of the trial. From that directory run the following with a clean environment. SHA256SUMS checks regular files except itself. The probe also checks both proxies, the JAR, SQL and web files against the pinned release. Only the external ZIP digest ties all the rehearsal scripts to the reviewed build.

```sh
umask 077
sha256sum --strict --check SHA256SUMS &&
env -i ATS_C_TRIAL_MOUNT="$ATS_C_TRIAL_MOUNT" HOME=/nonexistent PATH=/usr/bin:/usr/sbin:/bin LANG=C.UTF-8 /usr/bin/python3 -I -B preflight.py
```

Stop on nonzero status or HOLD. A successful probe checks local prerequisites only.

## Restricted trial

Proceed only after supervisor approval and successful preflight. The fixture repeats preflight and validates both native nginx configurations in private scratch space before starting MySQL. Any configuration warning or error stops the test. Only the RESTRICTED proxy runs. No public DNS, SSH tunnel, payment provider or operator login is needed.

```sh
env -i ATS_C_TRIAL_MOUNT="$ATS_C_TRIAL_MOUNT" HOME=/nonexistent PATH=/usr/bin:/usr/sbin:/bin LANG=C.UTF-8 /usr/bin/python3 -I -B fixture.py --rehearse
```

Require zero exit, explicit fixture success and successful cleanup. The disposable database, launch record, generated principals and playback files belong to this run only. No previous launch receipt is valid. Do not publish raw logs, tokens or process environments. Retain release and package digests, tool versions, elapsed time, peak resources, individual outcomes and cleanup status.

Acceptance requires the intended private nginx prefix, matching proxy and application mode, distinct MP3 stream with matching byte ranges at the beginning, middle and end, denied original access, matching identities and roles, cleared refresh state on logout and no actual charge, refund or message. Record only assertions the runner performed. Sales UI in a real browser, all supported payment states, independent restoration and external delivery require separate acceptance. Never infer readiness for LIVE from this run.

## Exit and failure

On identity mismatch, resource pressure, unexpected traffic, ambiguous state or approaching the cutoff, stop the disposable group. Never signal a host service, use a shared nginx PID, or retry a partial projection. Verify the supervised group is empty and all private listeners are gone. Discard the entire disposable guest including temporary nginx prefixes after collecting sanitized results. Confirm the original service and backup plan remain unaffected through the separately authorized operator procedure. A failed cleanup or missing verification is a hold.
