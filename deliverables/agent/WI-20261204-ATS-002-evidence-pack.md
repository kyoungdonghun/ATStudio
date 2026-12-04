# Prepare a full restore alongside the live pilot

## Scope and provenance

[Handoff](WI-20261204-ATS-002-handoff.md) · [approved requirement](../user/REQ-20261203-ATS-002.md). The approved December 4 scope covers sizing, configuration and synthetic verification. This work used the local Windows checkout on `main` at `abc1507bbac33f4e99b9caca925a1d5f8013d429` with unrelated existing changes. No copy of a production object, DB record or application secret was needed for preparation. The four Tier 0 documents, security policy, quality gates and source records are listed in the handoff.

## Inventory and assumptions

| Source | Observation | How to use it |
| --- | --- | --- |
| [WI008, Dec 3 source sizing](WI-20261203-ATS-008-evidence-pack.md) | Original audio 9,679,158,856 B in 210 files; streaming files 537,683,517 B in 209; additional media 743,955,117 B in 41. Release tree 75,211,116 B. DB data and indexes 4,014,080 B across 43 tables. | Original, processed and other media all contribute. These source values were collected before capture. The DB table estimate does not measure the total physical footprint of a running second MySQL instance. |
| [WI010, Dec 3 verified snapshot](WI-20261203-ATS-010-evidence-pack.md) | Snapshot `dd1a8071`, 667 files including manifest, 11,037,382,803 logical bytes. Local restricted evidence `build/WI-20261203-ATS-010/final-native-safe.json` records the full snapshot ID. | Size the work volume from the logical snapshot contents. The 10,216,844,896 B object-store increase and 10,287,336,584 B total across seven recovery points describe different quantities. |
| [WI001, Dec 4 production preflight](WI-20261204-ATS-001-evidence-pack.md) | Available disk 82,476,896,256 B (76.81 GiB), MemAvailable 6,881,048 KiB (6.56 GiB). | Dated measurements for an initial feasibility check. Query the actual intended filesystem, total and available bytes, quotas, inodes, memory and workload again before a native start. |
| [Small prior-mode restore](../../deploy/single-vps/backup/ONLINE-RESTORE.md) | Existing tool caps retrieval at 288 MiB and target at 4 GiB, and requires the source to be stopped. Its isolated MySQL comparison excludes application startup. | Preserve these conditions for its original entry point. A separate same-host candidate must provide isolation from running production, including from accidental scheduler and credential use. |

## Capacity decision

WI008 grouped the 41 other media files for sizing. Their exact membership, any frontend assets and every included setting must be established from the captured manifest during the authorized restore. [WI009](WI-20261203-ATS-009-evidence-pack.md) limits reconstruction to the capture's approved inputs. The full snapshot count does not establish a complete machine image or independent recovery of production credentials.

One GiB means 1,073,741,824 bytes. The candidate budgets both copies simultaneously. The quarantine copy is verified before any serving path is materialized. Even if immutable media are eventually served directly from verified storage, this calculation retains the second-copy allowance.

| Peak disk component | Bytes or allowance |
| --- | ---: |
| Complete quarantined input including manifest | 11,037,382,803 B |
| Complete serving/verification copy (worst case) | 11,037,382,803 B |
| Isolated database, redo, undo and SQL work | 4 GiB |
| Restic cache and retrieval work | 2 GiB |
| Runtime and tools image | 2 GiB |
| Logs, metadata and other bounded scratch | 1 GiB |
| **Maximum planned work / allocation** | **31,738,442,022 B (29.56 GiB)** |

The free-space requirement before allocation adds **2 GiB for concurrent live growth** and a free-space floor of **max(20% of the actual target filesystem capacity, 10 GiB)**. For example, a filesystem of exactly 100 GiB would need 55,360,762,150 B (~51.56 GiB) available. That example leaves 27,116,134,106 B above the threshold against the December 4 free-space reading. The exact total for that reading was not published. Reserve actual backing space for a capped target; do not count sparse nominal capacity as reserved or combine free space from unrelated mounts. Budget inodes, block rounding and filesystem overhead against the measured allocation on rehearsal media. An insufficient cache, database, runtime or log allowance stops the trial for reconciliation.

Bound the combined rehearsal processes, including cache, to 3 GiB RAM. Require another 2 GiB for the operating pilot. Against the December 4 reading, the margin above that 5 GiB threshold was 1.56 GiB. On the day, check resource pressure, the actual shared filesystem and live service activity throughout. Existing application data and storage are already reflected in the free-space observation. No process should reclaim host-wide caches or stop the public application.

At an **assumed** sustained 16 MiB/s, one sequential pass over the logical bytes takes ~11.0 minutes; at 8 MiB/s it takes ~21.9 minutes. Restic pack fetching, metadata, DB import, JVM startup, verification, local I/O and cleanup add time. Compressed wire volume and duration were not measured here. Preserve the private internal storage route, confirm its current availability, access and terms without external fallback at execution. No new snapshot or storage subscription is part of this estimate. Keep the 02:00–04:00 KST interval free around the 03:00 backup; admit only a bounded rehearsal whose entire runtime and teardown fit before the protected interval, and check actual active backup work separately.

## Historical snapshot selection

The exact snapshot recorded by WI010 is `dd1a80714b038a3d3c7fd99be51919ebc1248f962c2d16236b88ea691fd06fd0`, receipt digest `503ce9e1ad7bff0861eacd13a7d6e24eccabc97f816901a43caf46eb00883a2c`. The online state is a moving pointer. The existing [bind_capture](../../scripts/deployment/backup/online_restore.py) requires its current `last_good` and raw receipt digest to identify the same capture. After a newer night's success, it cannot establish historical custody on its own. A later native run must bind the immutable capture receipt, original run and outer completion/disposition, repository identity and manifest to the full ID, verify their hashes and compare the exact snapshot inventory. The short ID, latest pointer and this document alone cannot authorize reading data. On discrepancy retain the evidence and stop. Never rewrite production state to make a historical restore claim pass.

## Reproduce the capacity example

Run from the checkout root. The total disk size and free inode count are example inputs; available bytes and RAM are the archived Dec 4 observations. The date is an offline planning input. SA verified the resulting 55,360,762,150-byte requirement on Windows. The command performs arithmetic only.

```text
python -B scripts/deployment/backup/full_restore_prep/plan.py capacity --disk-total 107374182400 --disk-available 82476896256 --memory-available 7046193152 --inode-free 8000 --at 2026-12-05T11:00:00+09:00
```

## Independent synthetic recovery

RE executed `python -u -B scripts/validation/synthetic-full-restore/windows_roundtrip.py` on Windows on December 4. It used a local encrypted Restic 0.19.1 repository, MySQL 8.0.45, a generated catalog and the byte-identical pilot JAR (SHA-256 `199465b5b8f6cdb9a61e43916a305ff7a21941dcc9dfd74a04f2ec6370a83033`). No VPS connection, provider submission, historical snapshot download or production DB connection was used.

| Check | Observed result |
| --- | --- |
| Encrypted backup and separate restoration | Six files totaling 70,716,605 B including JAR and an 84,029 B SQL dump. Original DB stopped before restoration into a new datadir. Restic verified its restore and the fixture checked expected file hashes. |
| SQL round-trip | MySQL import and re-dump succeeded. Compared all 43 tables and eight fixture rows with the existing structural/row comparator. The final Windows rerun reused the planner's rendered JDBC/Java configuration, freshly generated clone credentials and 43 per-table SELECT grants. SELECT succeeded; MySQL denied UPDATE with error 1142. |
| Recovered application | Catalog, track detail/tags and thumbnail returned the expected content. An unselected track returned HTTP 404. Beginning, middle and end ranges each returned HTTP 206 with the expected Content-Range and 256 exact audio bytes. Direct public access to original audio files and to a private notice attachment was denied. FFmpeg decoded the restored PNG, WAV and MP3. The frontend and a complete native pilot configuration were not exercised. |
| Bad input and cleanup | The fixture rejected both a corrupted and a missing file. Target and source DBs, app and temporary repository were cleaned up. An initial Windows loopback account mismatch and MySQL monitor-child handling, then an HTTP helper naming collision, were fixed and re-run. |

The initial 5-file/6-row fixture also completed. The final results above come from the revised 6-file/8-row fixture with real media formats, production-style media paths and a private attachment. This trial tests the actual JAR/database/file flows at fixture scale. Its local configuration redirects provider destinations to loopback and uses fresh credentials; it does not exercise Linux namespaces, kernel firewalls, AppArmor, hard quotas, live contention, external billing or full-size timing. See the [fixture instructions](../../scripts/validation/synthetic-full-restore/README.md).

## Isolation candidate and native acceptance

The [offline planner](../../scripts/deployment/backup/full_restore_prep/plan.py) renders trial-specific systemd definitions. The application and MySQL share a loopback-only network namespace and use distinct clone identities beneath a bounded slice. Only the clone datadir is writable for MySQL. The application receives read-only staged media, the pinned JAR and independent synthetic credentials. A separate [runtime probe](../../scripts/deployment/backup/full_restore_prep/runtime_probe.py) inspects the actual process/net namespace identities, filesystem bindings, listeners and privileges once future native admission has placed the synthetic units. A clean offline rootfs, isolated mount and disk limit must exist on the target. The operation also requires fresh space and load readings; executing a parser against example values cannot establish those conditions.

MA and SA independently reran the final `python -B -m unittest discover -s scripts/deployment/backup/full_restore_prep -p "test_*.py"`: seven tests passed on Windows. MA also confirmed all 21 tests in the existing online restore regression suite. The preparation group covers exact/insufficient capacity, a time window that overlaps the nightly backup, historical receipt binding with subsequent latest updates, isolated unit definitions, fresh clone credentials, and checks for mounts/listeners. The actual Linux service runtime and impact on user traffic remain unverified.

For a later authorized trial, stage only root-owned, hash-verified members under fresh trial directories, enforce quotas and namespace restrictions with dummy data on the target first, bind the approved historical snapshot, then validate files, SQL and application behavior. Confirm the live pilot and timer before/after and distinguish reading from the internal storage endpoint from any external transfer. On failure stop only the trial's processes, retain nonsecret bounded evidence and reconcile any target before retry. No production units or files were installed by this preparation.
