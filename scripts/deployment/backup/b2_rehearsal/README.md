# B2 backup rehearsal preparation

WI-20261212-ATS-034 · [Local scope](../../../../deliverables/user/REQ-20261212-ATS-007.md) · [Evidence](../../../../deliverables/agent/WI-20261212-ATS-034-evidence-pack.md)

## Reproduce offline

Run from a trusted local checkout containing the reviewed WI020 candidate and WI031 ZIP. Use the recorded Windows Python 3.14.3 environment. These commands need no keys, live configuration or remote access.

```powershell
$lab = 'scripts/deployment/backup/b2_rehearsal'
$out = 'build/WI-20261212-ATS-034'
python -I -B -m unittest discover -s $lab -p 'test_*.py' -v
python -I -S -B "$lab/prepare.py" --check
python -I -S -B "$lab/calendar_check.py" --first 2026-12-13 --check "$out/calendar-example.json"
```

For a **first build only**, use `python -I -S -B "$lab/prepare.py"` in place of the second command. This creates the fixed directory once. Existing destinations return `OUTPUT_COLLISION`. Use `--check` to reproduce both files in memory and compare the exact directory contents. Any missing evidence, altered input, failed child or mismatched result requires review. Preserve partial results.

- `b2-inspection.zip` contains the unchanged unarmed WI031 `b2-daily.zip`, the standalone WI032 `host_check.py` and `SHA256SUMS`. Verify the outer digest against the independent [WI034 evidence](../../../../deliverables/agent/WI-20261212-ATS-034-evidence-pack.md) before relying on its inventory. The WI020 release, signer and commissioning inputs stay out of the bundle.
- `calendar-example.json` stays local. December 13–19, 2026 KST are synthetic. The sample uses the WI031 units, 16 MiB SQL limit and eight placeholder proxy locations. Its Windows task is disabled. Never install this example or the earlier WI021 draft.

## Future host inspection

Only after authorization for the actual target, verify the exact three members and their digests in an isolated root-controlled input directory. Keep the worker ZIP closed. The intended standalone invocation is

```sh
/usr/bin/python3 -I -B /run/atstudio-b2-rehearsal-input/host_check.py --archive /run/atstudio-b2-rehearsal-input/b2-daily.zip
```

The host check needs system site packages. Adding `-S` intentionally blocks it. Exit 2 or missing evidence means hold. Exit 0 reports sampled prerequisites only. It reserves no resources and starts no worker. Check the running B1 app and database, idle backup services, elapsed timer, unused lab paths, toolchain, systemd, cgroups and capacity outside 00:25–04:00 KST. Before a separate synthetic run, verify containment, network denial, locks, filesystem and process limits, disposable fixtures, cleanup and B1 continuity. No installer is included.

## Before actual B2 backups

1. [December 12 observations](../../../../deliverables/agent/WI-20261212-ATS-001-evidence-pack.md) showed the December 5–11 B1 timer had exhausted its dates and the PC task was disabled. Recheck actual state. The worker expects exactly **14** historical snapshot IDs. Reconcile every difference, including additional snapshots. Preserve them all and review any necessary baseline or code change.
2. Follow the [worker checklist](../b2_native/README.md) for the actual WI020 release, 52 tables, source state, storage, time, cost and separate approval. Protect the current erasure ledger independently and use a signer on a separate Linux machine outside the VPS. Keep its private key away from the worker.
3. Agree on fresh dates. Bind the B2 timer, PC, exact proxy routes and alert authorization together. The old monitor expects ATSMON1 and rejects the policy-specific ATSMON2 probe. Supply a reviewed B2 adapter and fresh PC enrollment. Verify authentication, denials, signed receipts and alert delivery in the authorized environment.
4. On drift or uncertain results, withhold the bundle and any activation. Preserve all earlier evidence, claims, seals, receipts and snapshots. Reconcile before retrying. A successful receipt still needs independent restore verification with current erasure evidence.
