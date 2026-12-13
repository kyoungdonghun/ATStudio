# WI-20261213-ATS-058 · First encrypted B2 point

2026-12-13 KST · sa · Windows, synthetic storage · [Handoff](WI-20261213-ATS-058-handoff.md) · [REQ006](../user/REQ-20261213-ATS-006.md) · [User summary](../user/WI-20261213-ATS-058-summary.md)

## Summary and scope

- [x] Create and recover one bounded B2 point in a distinct namespace. Validate the exact immutable release, all captured rows and counters, schema inputs, ledger and media tree. Inspect the previous inventory and read back every encrypted object.
- [x] Reject unexpected namespaces, existing uploads, changed snapshots, readback corruption, lost responses and absent publication authority. Preserve the prior repository. No deletion, prune, retention automation or bucket creation.
- [x] Use local synthetic inputs only. No real secret read, external traffic, remote command, Git operation, application change or service launch. MA controls host admission. The live upload and recoverability remain unverified.

## Reference documents

| Tier | Injected material | Role |
|---|---|---|
| 0 | Core principles, development and documentation standards, glossary | Project and reporting rules |
| 1 | Security policy, quality gates and access control policy | Boundaries |
| 2 | AGENTS, context-injection-rules, docs/index, React guidance, ADR-20261212-001, REQ003–006, WI029, WI032–033, WI038, WI046, WI053, WI054, b2_cutover and b2_native | Approved scope and release contract |

The sa handoff applies Tier 0–2 from the project's context injection rules. Additional integration references are WI049 schema, WI056 storage, WI059 authority and WI060 capture. MA confirmed a current root of 15 snapshots, 639 objects and 10,334,516,835 bytes, plus an empty B2 namespace, separate history namespace and installed Linux restic digest. The test models that shape in memory. MA also identified the 15-point overlay used by the sealed WI046 bundle.

## Evidence pointers

| Source | SHA-256 |
|---|---|
| [Framing and manifest](../../scripts/deployment/b2_initial/payload_058.py) | eaf743e9f1fcaaa7de93921a31ea48bbb7cf6198efc84defd40a0f30af38a6ef |
| [Local-only restic](../../scripts/deployment/b2_initial/local_058.py) | 81e165adb0d2e9a6cc263480e3e50443d6f106e3c5ac759665f001acd7b72d2d |
| [Store and readback](../../scripts/deployment/b2_initial/store_058.py) | 5e5cf5701ba1c88689e9a356136c22ad29915d13df1fe62ae735882c39f72c1c |
| [Synthetic fixture](../../scripts/deployment/b2_initial/synthetic_058.py) | af5ec9d6b7c1ec33931c472aefcb0de6865c4f6731d17ff2e1d1627643ab6257 |
| [Fault and integration tests](../../scripts/deployment/b2_initial/test_058.py) | 62ee483196827668ac7b62e9858a08654c85cf1a4c47f71c1e5d198f7e61c195 |

## Commands and outcomes

~~~powershell
python -I -B -S scripts/deployment/b2_initial/synthetic_058.py
python -I -B -S scripts/deployment/b2_initial/test_058.py
~~~

Use the pinned Windows 0.19.1 executable, WI046 release.zip, WI060 synthetic capture, five migration scripts and WI049 original schema as named in synthetic_058.py. A one-time --handoff invocation saved only the restored synthetic DB and initial ledger under build/WI-20261213-ATS-058/readback for WI060. Omit this argument for repeatability. Temporary password and local work directories are disposable.

- Early probes found one missing table name in the source allowlist and Windows-specific restic metadata. Added album_tracks. The Windows snapshot source includes the drive, while the actual ls node and dump path are /initial.archive. The corrected direct restore verified 176 entries and 79,960,995 plaintext bytes from 10 encrypted objects totaling 79,968,694 bytes.
- WI060 took that restored DB into a new disposable MySQL instance. The peer reported 52 tables, 2,972 rows, 44 next-ID counters, eight tables without counters, 30 pending pilots and zero repeated deletions. [Peer log](../../build/WI-20261213-ATS-060/archive.log).
- Five tests passed in 16.113 s. The synthetic S3 transport exercised a fresh independent encrypted point, 10 objects totaling 79,970,009 bytes, complete readback, then new-session read-only recovery. All 176 entries including 152 frontend files, the JAR, six schema inputs and synthetic media matched. Ciphertext sizes vary between random repositories. Prior object metadata remained equal.
- Fault cases included wrong endpoint or layout, traversal, stale or locked inventory, exposed ACL and policy, oversized inventory, unapproved file, altered release, invalid manifest size, receipt mismatch, occupied prefix, missing snapshot, corrupted body and a timeout after storing a new object. A lost acknowledgement left one attempted write, prevented replay and blocked another publisher against that prefix.

## Host contract and follow-up

1. Keep the original B1 service and root repository intact. MA must hold the existing backup lock and single-writer fence, stop competing changes, verify the internal route and approved cost scope, independently compare the B1 snapshot list and exact listing checksum with the predecessor, check time and resource limits, and protect the B1 password recovery path. The native factory consumes the checked B1 config, a new empty root-only workspace, a live fence predicate and pinned runtime and restore modules. Use a clean isolated process with private umask, limited resources and sanitized error reporting. No external callbacks from a test harness.
2. Supply a six-key mapping to payload_058.catalog and Store.publish with db, ddl, media/public, media/private, release and authority mapped to disjoint absolute directories. Include only the reviewed capture, exact six DDL files, bound B2 media copy, WI046 nonsecret JAR and frontend, and initial pilot ledger. Keep service secrets and runtime settings outside. Bind the independently approved DB digest, initial ledger, complete media inventory and immutable release to the returned proof before publication. Require prior from a trusted B1 listing and repository ID. The tested caps are 12,000,000,000 bytes each for framed plaintext and new encrypted bytes, 4,096 new objects and 25,000 objects across the bucket. Allow three full payloads plus working headroom on disk. Actual costs and provider behavior were not measured.
3. The claim callback must durably copy pending.json off-host, check its digest against the argument and consume a one-time operator claim before returning true. The storage adapter writes only ciphertext and local restic metadata under b2-initial-v1 followed by a random UUID, digest of the object inventory and allowlisted restic names. No restic client touches S3 directly. A separate B2 history prefix must remain unchanged during publication. Existing boto lacks conditional PUT. Unique names, a single writer, immediate prior absence, disabled SDK retries and exact post-read checks reduce race risk. These checks cannot replace an exclusive writer. Stop if exclusivity is uncertain.
4. Restore with Store.readback using the retained independent receipt and digest in a clean workspace. Treat output as quarantined. Require matching latest independent WI059 history, WI060 clean DB recovery and exclusion replay, plus media consistency and startup checks before any release. Never trust an old ledger to authorize deleted accounts. The post-upload receipt proves byte equality only. Review retention at day 30 KST. No automatic removal.

## Risk and rollback

On uncertainty hold the cutover. Preserve B1, pending claim and every remote object. Reconcile ambiguous uploads read-only. A partial prefix does not authorize another attempt, replacement or deletion. Protect copy and quarantine materials as sensitive. The local synthetic transport does not prove real provider ACL, routing, throughput, available space, Linux process containment, persisted external receipt or B2 installation. WI061 must verify the joined owner path and remaining operational conditions.
