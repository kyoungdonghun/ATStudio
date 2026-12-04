# Evidence Pack · WI-20261203-ATS-010

## Outcome

WI009 stopped at PINNED after sealing the original DB dump and media reference manifest. WI010 completed the first transfer of that sealed capture on the production VPS under a separately bounded recovery identity. The original HOLD was preserved. The verified snapshot, deployed Java RELEASE marker, empty capture guard and durable outer disposition were observed together at 23:37:15 KST on December 3.

## Traceability

- [Approved scope](../user/REQ-20261203-ATS-002.md) and [WI010 handoff and superseding execution decision](WI-20261203-ATS-010-handoff.md).
- [WI009 native evidence](WI-20261203-ATS-009-evidence-pack.md). Source identity and scope follow the standards and security policy listed in the handoff.
- [Inner retained completion](../../scripts/deployment/backup/online_capture.py), [outer custody and disposition](../../scripts/deployment/backup/outer_recovery.py), [first-release tests](../../scripts/deployment/backup/test_retained_capture.py), [owner and disposition tests](../../scripts/deployment/backup/test_outer_recovery.py).

## Evidence by environment

The VPS operations agent read the original transient owner record. Invocation ID and ExecMainPID matched the launch record, main and control PIDs were zero, execution ended with an exit-code failure, and the original cgroup was absent on the same boot. App and DB invocation, PID and start ticks matched the launch evidence. The original WI009 outcome was six stored snapshots, 29 objects and 70,491,688 bytes. The failing capture created no snapshot.

The local test drives a synthetic PINNED failure through the original live-claim format, real outer disposition and real inner retained transfer code, with a fixture repository runner and mailbox peer. It checks a single backup, a single RELEASE, immutable original HOLD, repeat disposition and a valid ledger scan. The authority must bind the prior termination evidence, source hashes, old config, old run, seal and dump. An unresolved competing run blocks before the transfer. Independent inner tests cover lost release acknowledgement, changed release/settings, and ambiguous transfer artifacts. These fixtures do not measure full-size recovery performance or prove an actual restore.

## Reproduce locally

From `scripts/deployment/backup` run `python -B -m unittest test_outer_recovery test_online_reconcile test_retained_capture`.

## Operational boundary and interruption

The original one-use grant remains consumed. The proposed recovery must avoid a new FREEZE or DB dump, preserve the six historical restore points and keep truthful original capture time. A transfer or release with an unknown outcome requires reconciliation against durable markers and repository evidence. Preserve the original HOLD, captured bytes and all new recovery evidence. Never reset a claim for a repeat backup. A verified online snapshot and Java release still require a separate restore exercise to establish full-corpus restore capability.

## Review status

Outer and inner code have local functional evidence. Native prelaunch review requested an independent pinned review artifact, locked source/repository preflight and narrower service mounts for the cache watcher. See subsequent entries for operational results.

### Local integration and bounded VPS scratch evidence

On December 3, the Windows test invocation above passed 34 tests. The integration exercised the actual inner and outer functions through the fixture repository and app mailbox. After a second invocation, backup and release command counts remained exactly one each. It rejected altered termination evidence and competing unfinished work before entering the retained transfer.

Operations repeated the 480 MiB scratch read on the VPS with the final watcher arrangement. A dynamic, non-root UID with zero effective capabilities received one systemd-opened file descriptor for the target scratch cgroup's memory.reclaim. The worker and supervisor ended, the fixture was removed, and nine reclaim requests totaling 452,984,832 bytes were recorded across 74 loops, with a sampled peak of 109,068,288 bytes. The final sample before and after the last reclaim was 101,847,040 and 51,515,392 bytes. The earlier root-supervised exercise had a different peak. The scratch result establishes this watcher wiring on that host, not completion of a full media backup.

### Independent review disposition

The independent reviewer approved the assembled native candidate after the requested changes. Before first transfer the worker rechecks source and repository under the operation lock, and checks the expected repository again immediately before entering the retained completion. The worker binds its four effective capabilities and its service/supervisor identity, checks source-process memory masks, and requires the firewall cgroup bindings. The watcher now runs with a dynamic non-root UID and receives only the specific cgroup reclaim descriptor. It writes its own runtime directory. The remote helper and local packager both require code hash agreement with the independent review.

Independent review SHA256 was `e97f232addba101ea6cbccd05d6ea12a55db01101de117b005439af64ce26d46`. The local packager verified all 13 Python file hashes and produced bundle `97f901a5c413751137fc8914168d0ac0e6608cce1e3edda6999d3f3291070c8f`. Any source change requires a fresh review pin. Operations must preflight the final reviewed bundle on the intended VPS.

## Final native evidence · 2026-12-03 KST

Operations verified snapshot `dd1a8071` by checking its inventory and reading all 667 files including the manifest, totaling 11,037,382,803 logical bytes. The application guard returned EMPTY after RELEASE. The outer ledger recorded DISPOSED. Native status was first observed complete at 23:37:15 KST.

| Event | Time (KST) |
| --- | --- |
| Original sealed capture's data timestamp, recorded immediately before the DB dump | 22:42:37.737 |
| Full snapshot verification completed | 23:37:12.096 |
| Java RELEASE marker written | 23:37:12.738 |
| COMPLETE state written | 23:37:12.762 |

The repository grew from 70,491,688 to 10,287,336,584 stored bytes, a net increase of 10,216,844,896 bytes. Snapshots increased from six to seven and objects from 29 to 605, with zero remaining repository locks. All six previous snapshot IDs and the metadata fingerprint of all original repository objects matched the baseline. The preserved original failure, transfer receipt, existing Java release record and successful outer disposition bind to the same capture. Both helper services ended with PID zero. App and DB retained their invocation IDs. The public catalogue returned HTTP 200 and an unauthenticated one-byte audio request returned HTTP 206. The capture-control mailbox had zero pending requests. This check did not send an email.

Evidence owner: VPS operations agent, reviewed against local `build/WI-20261203-ATS-010/final-native-safe.json`. Full application/DB restore, incremental measurement, production daily schedule and continuously installed Windows monitoring remain separate work.
