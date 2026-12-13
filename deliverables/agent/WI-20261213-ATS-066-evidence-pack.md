# Evidence Pack for WI-20261213-ATS-066

[REQ006](../user/REQ-20261213-ATS-006.md) · [Handoff](WI-20261213-ATS-066-handoff.md) · [Summary](../user/WI-20261213-ATS-066-summary.md)

## Summary and boundaries

On December 13, 2026 KST, pg exercised the joined initial publication and independent witness on Windows. Both peers used local queues. Storage used a synthetic in-memory service. Windows DPAPI, private ACL enforcement, key generation, Ed25519, AES-GCM, restic publication preparation and separate restoration were real local operations on synthetic inputs. No live credentials, customer data, SSH, provider traffic, service operation, release, deployment or Git write.

- [x] [Source and shared frame validation](../../scripts/deployment/b2_cutover_host/point_owner.py) binds the independently approved WI058 catalog and prior B1 listing, live pilot seal, object inventory and WI059 history. It obtains readback before invoking a replay callback. Two fresh witness challenges bracket each of two complete ledger reads. The replay callback runs between them under the source fence. Each use of latest verifies the surviving live ledger again.
- [x] [PC peer](../../scripts/deployment/b2_cutover_host/point_owner_pc.py) consumes an existing WI062 enrollment under exclusive session lock. Before authorizing any object PUT, it writes the complete pending index and an independently recomputed digest into separate CurrentUser protected files in a new private sibling directory, verifies ACL and exact readback, and preserves the enrollment reference. It persists references for FENCED and OPEN before acknowledging those transitions.
- [x] [Synthetic contract and fault injection](../../scripts/deployment/b2_cutover_host/point_owner_test.py) exercises actual paired callbacks in a temporary directory. A mock replay validates the distinct restored files, binding digest, rows and seal against latest. It does not run MySQL or the production Linux WI065 supervisor.

## Invocation and data contract

MA owns the existing backup lock, true uninterrupted service and data fence, approved credentials, paths, telemetry, input pins, SSH and process boundaries. Import the modules from the verified b2_cutover_host directory in an isolated process. On the VPS use the pinned site-enabled Python with `-I -B` for boto3. Keep WI063/065 in the separately supervised `-I -S -B` process. The two sides must agree on the trusted prior mapping from store_058.baseline, exact expected proof from payload_058.catalog(roots, tick)[2], verified repository URI, and expiry in Unix seconds. Check them independently before accepting a wire frame.

```python
# VPS, with the supervised local replay bridge ready
store = point_owner.storage.native(config, work, fence, runtime, restore, seconds=budget)
build = functools.partial(point_owner.native_mirror, config, java, classes)
result = point_owner.run(send, receive, store, roots, expected, prior, repository,
                         expiry, required_until, build, claims, live_read, fence, replay)

# Existing Windows enrollment supplied to the PC peer by the private operator
result = point_owner_pc.serve(send, receive, parent/"key", parent/"receipts",
                              java, classes, public_der, enrollment, repository,
                              expiry, prior, expected, allow_open)
```

1. The source receives WI058's six disjoint roots, a new protected restic work directory, a separate durable history claims directory, an absolute JVM path and the pinned directory containing HistoryCrypto.class. The live reader returns the exact current source ledger bytes under permanent exclusion of writers. The fence returns the literal True only on a fresh validated observation. The required coverage horizon must be in the future and no later than expiry. The operator verifies that it covers all affected recovery points, pending operations and holds.
2. The Windows peer accepts a 44-byte public DER and the existing enrollment tuple of −1 and encrypted key digest. Never reinitialize the key. The new receipts directory must be a sibling of the existing key directory. It must not exist. The peer leaves the separately maintained enrollment seed untouched. References 0, 1 and 2 correspond to enrollment, FENCED epoch 0 and OPEN epoch 1. Do not choose an authoritative epoch by counting files.
3. Provide each peer with `send(frame_bytes)` and `receive() -> bytes` on one private, authenticated, ordered connection. The outer transport adds and strips exactly one LF, caps a body at 1 MiB, enforces a deadline, terminates both peers on errors and suppresses tracebacks and frame logging. Each body is a compact canonical JSON array. No raw event, DB row, bucket URI, secret, credential or private key crosses the paired boundary. Protect object IDs, proofs, signatures and approval digests as private references.
4. In order, the frame names are pending → claimed, seal → challenge, proof → fenced, two sign → signed pairs, local replay, two more sign → signed pairs, then open → opened. The source supplies a canonical verified receipt and SHA-256 in pending. The PC returns the matching digest, public DER hex and domain. Challenge nonces and encrypted history IDs bind the same fresh pilot admission. Each witness verification requires a response and local validation within 30 seconds.
5. Only the VPS-internal bridge receives `replay(restored_db_dir, expected["db"], latest)`. The callback must run a fresh authenticated WI065 replay under WI060 rules and return literal True. Each call to latest yields a tuple of exact raw bytes and head. Keep it private on the VPS. Preserve the no-site boundary and do not use a hash-only shortcut. The PC's `allow_open(receipt_digest, db_digest)` callback must independently check the approved point and all release prerequisites before returning literal True.
6. Both peers return identical private summaries containing receipt and DB digests, epoch, initial object count and bytes, history bytes and review date. Require both successful matching outcomes and final host controls before any exposure. The adapter itself never starts a service.

## Tests and artifacts

Windows main 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 with other prior and concurrent work. From the repository root run `python -I -S -B scripts/deployment/b2_cutover_host/point_owner_test.py`. Uses Windows Python 3.14.3, Windows PowerShell 5.1, JDK 17, WI058's pinned restic 0.19.1, WI046 release bundle, WI060 synthetic DB fixture and the original pinned DDL. Temporary test folders and processes are disposable.

Ignored build/WI-20261213-ATS-066/first.log records two tests passing in 67.138 seconds. Ten encrypted initial files totaled 79,969,867 bytes and one independent history object was 172 bytes. All 16 frames were observed. Separate readback in a new local workspace succeeded using the complete PC index. Denied signing after OPEN, changed media proof, corrupted independent digest, new publication against an occupied prefix, invalid frame sizes and order. The second run, unknown.log, exercised the lost first PUT acknowledgement and an initially false fence in 23.438 seconds. Only one write was attempted, both PC references to the pending upload survived and read-only reconciliation refused the incomplete prefix. No OPEN or replay followed.

The final combined.log records all three tests passing in 91.475 seconds with exit 0. A new random synthetic restic repository contained ten initial objects totaling 79,969,579 bytes. The same 16-frame protocol and single history object were verified again. Neither local run measured provider usage.

The final files are point_owner.py SHA-256 13e106de143a73537245ec07c817dac728ee62e36716a368e403c7fdbf971239, point_owner_pc.py 29d372ff8e3fb78bb6e3f2e2bca102624d45c5f0ae0b79ab739d76dc7603b5fd and point_owner_test.py 34c8e0529e4239319ac51c9f5d135e4fbcda6d0dcd8a1b77fa8579fe374fb65c. These three files, the report pair and ignored local logs were this WI's only writes.

## Risks and rollback

On unknown outcome preserve both peers, all claims and every object. Never restart the publication or repeat admission. Read the exact pair using `receipt, digest = point_owner_pc.load_pending(receipts, prior, expected, repository)`. Reconcile with `fresh_store.readback(receipt, digest)` in quarantine under independent authentication. A partial result does not authorize cleanup or a second attempt. OPEN plus loss of the authoritative source, a lost PC, rollback of all trusted references, or inability to verify current status blocks automatic recovery. No proof of production routing, provider write exclusivity, retention, Linux secret access, real MySQL recovery, independent PC survival or operational readiness. WI068 owns cross-review.

## References

WI066 injected context per .claude/config/context-injection-rules.json for pg. Tier 0 core-principles, development-standards, documentation-standards, glossary. Tier 1 security-policy, quality-gates, access-control-policy. Tier 2 AGENTS.md, docs/index.md, React guidance, ADR-20261212-001, REQ003–006, WI029/032/033/038, [WI058](WI-20261213-ATS-058-evidence-pack.md), [WI059](WI-20261213-ATS-059-evidence-pack.md), [WI061](WI-20261213-ATS-061-evidence-pack.md), [WI062](WI-20261213-ATS-062-evidence-pack.md), [WI064](WI-20261213-ATS-064-evidence-pack.md), b2_initial and b2_history.
