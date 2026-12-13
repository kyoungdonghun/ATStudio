# WI006 offline field checks

Use the [evidence and trusted hashes](../../../../deliverables/agent/WI-20261213-ATS-006-evidence-pack.md) from the approved review. This folder contains no SSH client, service installer, scheduler, commissioning data or remote backup implementation.

## Reproduce locally

Use Windows Python 3.14.3 from a trusted checkout with the recorded WI047/03, WI020, WI023, MySQL 8, JDK 17, ffmpeg and restic resources already present. Reserve the existing output directory for these records. On first preparation only, create the empty output directory and use `--build` once. Existing destinations collide. Preserve all partial evidence.

```powershell
$lab = 'scripts/deployment/backup/b2_field'
python -I -B -S "$lab/prepare.py" --check
python -I -B -S "$lab/test_field.py" -v
python -I -B -S "$lab/media.py"
```

The media test uses temporary local loopback databases and two Java boots. It compiles the fixture's Java network guard. It opens no external route, accepts no input paths and delegates disposal exclusively to the historical fixture. The first dump is imported. The second is checked by restoring and matching file contents. Retain the distinction when reporting results.

## Future authorized operator

Only the designated operator can select the target and the existing pinned SSH route. Confirm host identity, independent approval, root-controlled system interpreter, trusted system site, /run and command integrity before execution. Verify the exact byte digest locally. Deliver the raw stdin file once to `/usr/bin/python3 -I -B -S -` using the approved noninteractive root channel. The wrapper itself omits site packages. Each original WI047/03 probe runs unmodified via isolated Python stdin with system site enabled. No credentials or command parameters are embedded. Allow for two bounded probes of up to 45 seconds each plus transport time. Never retry on ambiguous results.

1. Use `observe.stdin` separately. This includes only the pinned probe. It samples prerequisites without staging, expects the missing archive and always exits 2. An exclusive ARCHIVE_MISSING_ONLY result is necessary to consider the next step. Every additional blocker requires reconciliation and re-observation. There is no automatic continuation.
2. Only with authorization for staging and an open time window, use `stage.stdin`. It repeats observation before attempting exclusive creation of /run/atstudio-b2-rehearsal-input. Unexpected existing paths halt both modes. Only the pinned worker ZIP and probe are written, mode 0600 inside a 0700 directory. The probe checks the archive as opaque bytes. The same probe bytes are supplied via stdin. The worker is never unpacked, imported or launched on the host. Before cleanup the wrapper rechecks the directory, inventory, file identities, ownership, modes and hashes. Only the two files created in this invocation may be unlinked. A new or changed file causes a hold. Check for cleanup VERIFIED and PREREQUISITES_SAMPLED with exit 0. A missing frame, transport failure, stderr, partial staging, unexpected state or uncertain cleanup requires preservation and independent reconciliation.
3. Linux ownership, package resolution and systemd responses require actual host observations. The original clock guard blocks 00:25 inclusive to 04:00 exclusive and 21:16 through 23:35:00 inclusive KST. Allow the whole inspection to finish with margin. A successful sample does not reserve resources or authorize execution. A separate lab still needs proven mount, network, resource, process, clock and B1 isolation and its own bounded recovery plan. Preserve existing B1 artifacts, evidence and schedules.
