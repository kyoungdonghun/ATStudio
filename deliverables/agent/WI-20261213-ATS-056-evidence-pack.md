# WI-20261213-ATS-056 · Standalone B2 TEST service rehearsal

2026-12-13 KST · se · Windows and disposable Ubuntu Noble. [Handoff](WI-20261213-ATS-056-handoff.md) · [REQ006](../user/REQ-20261213-ATS-006.md) · [Summary](../user/WI-20261213-ATS-056-summary.md)

## Summary and DoD

- [x] Render a complete replacement atstudio.service from pinned sources. Require the dedicated B2 DB and non-overlapping storage identities. Retain WI052 credential, host, runtime and JAR checks.
- [x] Verify startup refusals and B2-only file access in Linux. Compare the real isolated Java storage guard and the sealed backup observer's relevant checks on synthetic inputs.
- [x] Preserve WI046, WI048 and WI052 products. No user credentials, app startup, real DB, network, SSH, production access or Git operations. No B1 file moves or edits.

Tier 0 core principles, documentation and development standards and glossary. Tier 1 security, quality and access policies. Tier 2 AGENTS, context injection, decision entry, React guidance, ADR-20261212-001, REQ003–006, WI029, WI032–033, WI038, WI041, WI046, WI048 and WI052, single-VPS systemd and backup code. MA supplied the intended CPU, memory, UID/GID, JDK path and port, plus the B1 dependency and write-path conflict.

## Candidate and reproduction

| Input | SHA-256 |
|---|---|
| [Standalone template](../../scripts/deployment/b2_release_check/atstudio-b2-056.service.in) | 8140266fa820b2d7f7a36cd456758b303320c8225400600c4e06477e0584a255 |
| [Storage checks](../../scripts/deployment/b2_release_check/storage_056.py.in) | 8aeb38013ce23d3646b473772bd58a0fcdf922a9ae39357091fad6a1c4a28f32 |
| [Renderer](../../scripts/deployment/b2_release_check/build_056.py) | 5763a02bf8b40c3f5a0cdf596bf415a598a7ef286e6f9035fa77d761b63b67ef |
| [Local tests](../../scripts/deployment/b2_release_check/test_build_056.py) | af10c32b296cc7dad04ca891bc9bab55c080a18504e6401f191bd2ec83cd9fe3 |

~~~powershell
python -I -B -S scripts/deployment/b2_release_check/test_build_056.py
python -I -B build/WI-20261213-ATS-056/check.py 04
~~~

Choose a new two-digit attempt above 03. The harness requires the original WI035 pinned local QEMU inputs, WI052 synthetic harness and WI044 JAR. [Receipt](../../build/WI-20261213-ATS-056/03/result.json) SHA-256 70aa9b23f19490f4bf207f25311d3c52021c93dae4d376ecca1c034f6d29ed53. The two synthetic mailbox IDs generated these local outputs.

| Output | SHA-256 |
|---|---|
| [atstudio.service](../../build/WI-20261213-ATS-056/atstudio.service) | 045493615085760315ddfb9d179fddc18dbd77c4fee586d92bd48c276c1aacb3 |
| [launch_056.py](../../build/WI-20261213-ATS-056/launch_056.py) | c31ce09a4d7fd49273f415eff61a069ec9136b1c687cfdaa99c5aae3f9280f2b |

## Results

1. Windows tests passed 6/6. The initial simulated Linux paths used the Windows separator, and the system Java shortcut wrote a launcher diagnostic inside the disposable scratch folder. The temporary fixture was retired. The focused rerun passed after using POSIX path objects and JDK 17 directly. Compilation used isolated scratch, explicit classpath, no annotation processors, disabled JVM performance files and no inherited Java options. The final scratch folder was empty and the entire fixture was retired. Rendering uses in-memory compile only.
2. The actual WI044 StorageContinuityGuard class rejected an existing stale marker while preserving its bytes. It accepted a fixture with the fresh exact marker and checksummed EMPTY state. No Spring process ran. From the sealed WI046 b2-daily.zip, the test exercised the observer's mode checks, binding expression and continuity validation against the new path arguments using synthetic fields. A corrupt state failed. This does not attest a current host observation or a backup.
3. Ubuntu used a throwaway QEMU snapshot, one CPU, 1536 MiB, no NIC, disabled SSH and no SSH host keys. The full synthetic unit refused to start with the B2 DB service absent. A temporary prerequisite service then simulated success. systemd-analyze verify passed. The unchanged WI048 enrollment round trip used disposable values and the launcher verified the exact WI044 JAR. An executable at the JDK path stood in for Java. It validated inherited input digests, checked that application arguments contain no prior media path or key, read the two synthetic copies, created and retired writes under both new roots, mailbox and continuity directory, and checked ledger write permission. Both B1 sentinels and their original binding survived unchanged.
4. The active test process had the B2 DB Requires and After edges only for the database, no drop-ins, no PartOf or BindsTo, infinite RuntimeMaxUSec and zero ControlPID. CPUQuotaPerSecUSec was 1 s and MemoryMax was 3221225472 bytes. The test measured properties, not throughput. Service stdout and stderr went to /dev/null. The probe diagnostics and synthetic secrets did not appear in the service journal. Command lines, selected files and mount retirement were checked. No claim about all possible application logs, swap, host admins or future instrumentation is implied.
5. A B1 binding and a non-writable B2 root each blocked the child with ExecMainStatus 78. With Type=exec, systemctl start returned success before both refusals. Require stable final process, correct JDK command, active state, effective unit, database identity, real application health, file checks and writer admission before routing users. Both services stopped, credentials unmounted and snapshot powered down. Input pins matched after 151.5 s and no temporary VM files remained.

## Field contract and risks

- Call build_056.render(previous_mailbox, approved_mailbox) privately with exact distinct absolute WI046 paths. The values in the receipt are fixtures only. Reproduce and pin the rendered bytes independently. Retain WI052's protected paths, approval inputs, exact role pins, systemd credential ACL, encrypted object and JDK contract. Install neither the earlier drop-in nor any earlier unit override. This is a full staged replacement of the same service name after an authorized exclusive fence. The old B1 app cannot coexist as a writer. No automatic start, restart or boot enablement is provided.
- Use the actual approved atstudio-b2-db.service, independent MySQL UUID and loopback 13316. The launcher rejects B1 port 13306. Dependency ordering does not prove DB identity or readiness. Preserve the dedicated B1 database and its old atstudio-db.service separately. The replacement service cannot reach /srv/atstudio or the prior bridge root in its service namespace. Its only listed write paths are /srv/atstudio-b2/public, /srv/atstudio-b2/private, the new mailbox and continuity directories and the exclusions ledger. Private temporary storage is separate.
- Under the existing WI052 approval JSON, add storage with b1 and b2 mappings. Supply independently observed integer pairs [st_dev, st_ino] for public, private, mailbox and continuity in each, plus ledger in b2. The old and new sets must be disjoint. Only the new identities can be checked directly from the isolated service. Require root-controlled parents, app UID/GID 999/988, 0700 app directories and 0600 individual files without extra POSIX ACLs. The operator must separately prove complete inventory, independent copies with no source hard links, no alias or hidden mounts, no other writer and stable service controls. Root identity checks alone do not establish leaf file independence.
- Under an approved, fenced copy procedure, exclude the old private/.continuity-owner and every legacy control state from the new copy. Preserve the old files in place. Separately create the new private/.continuity-owner exclusively with the new absolute continuity path, public root and private root in that order, one LF-terminated line each. The target marker must have a single link. Its bytes must match binding_bytes(). Require an independent empty owner.lock and checksummed capture.state matching empty_bytes() and a fresh four-directory mailbox. Never reset existing state to force admission. The launcher reads and verifies these structures without creating, repairing or moving them. Any existing state, source capture or pending command needs reconciliation under the approved fence before use.
- WI046 b2_observe.py checks both effective root arguments and the exact continuity binding. The daily branch of outer_recovery.py lines 328–337 uses daily_services(), before the pilot-only database name comparison. Recommission the actual daily source baseline for the two new invocations, unit bytes, process, machine/boot, effective paths, DB access and new controls. The existing check of /var/lib/atstudio/tmp as backup settings does not grant the application write access there. No daily service, controller, Nginx media route, restoration or provider was activated or verified here.

Local rollback consists of withholding the candidate. Field failure must keep routing and writes fenced, preserve both instances, old media, exclusions, credentials, claims and receipts, and use the separately reviewed recovery plan. Never restart a stale B1 copy after new B2 writes. WI054 reviews these gates.
