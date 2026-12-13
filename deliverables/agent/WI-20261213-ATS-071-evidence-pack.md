# Evidence Pack for WI-20261213-ATS-071

[REQ006](../user/REQ-20261213-ATS-006.md) · [Handoff](WI-20261213-ATS-071-handoff.md) · [Summary](../user/WI-20261213-ATS-071-summary.md)

## Summary and scope

On December 13, 2026 KST, pg connected the WI066 peer protocol to the WI070 publisher contract using strict bounded pipes and a commitment to the approved target, prior inventory, retention and budget. Windows synthetic tests passed. No live credentials, external communication, operator vault, server action, Git mutation, existing application change or policy change.

- [x] [point_link.py](../../scripts/deployment/b2_cutover_host/point_link.py) implements the host factory, Linux package preflight, media and admission comparisons, framed pipes and single publication. SHA-256 126272fd11b034fce6d55de9405cbea5c0dd0e92ccde3b51544d2729da542e2f.
- [x] [point_link_pc.py](../../scripts/deployment/b2_cutover_host/point_link_pc.py) commits the independent plan, supplies a new random challenge, checks the domain and returns control to the existing protected WI066 peer. SHA-256 8c478a947bee2e1302b8983b09031f7b2ba397bb3b22d95878e74056871d5c3a.
- [x] [point_link_test.py](../../scripts/deployment/b2_cutover_host/point_link_test.py) exercises two local OS pipes with WI058 and WI066 fixtures, disposable DPAPI custody and a temporary Java build. SHA-256 4e80e31dad7d7f451d8dce7dbaca7e3f5fe3e3be1d6efd6eb5fa21daaff86d40.

## Host and PC contract

Use the authenticated, pinned, private operator connection. The operator finishes the bootstrap before the peer exchange. Reserve stdin and stdout exclusively for the canonical LF-terminated JSON arrays, maximum 1 MiB before LF. Use only sanitized progress on a separately drained stderr. Enforce an outer deadline and terminate both peers on ambiguity. Never log frames, object names, exception contents or locals. PC sends WI071/1 first, the host responds with point, the PC acknowledges accepted, then the WI066 16-frame sequence starts. The PC receives a commitment to the media inventory and authorization values. It does not receive the media manifest, raw ledger, member rows, credentials or passwords. The server validates the current source files. The independently pinned prior and policy on both sides remain mandatory.

```python
# Linux owner, before entering WI070
publish = point_link.publisher(
    config=cfg, prior=prior, members=members, marker=marker, java=java,
    classes=classes, class_sha256=class_sha256, expiry=expiry, required_until=required_until,
    reader=sys.stdin.buffer, writer=sys.stdout.buffer, seconds=3600)
# Supply this callable as cutover.run(..., publish=publish, ...).

# Windows owner after bootstrap, using the existing approved signer
outcome = point_link_pc.serve(
    reader=remote.stdout, writer=remote.stdin, key_root=parent/"key", receipts=parent/"receipts",
    java=pc_java, classes=pc_classes, public_der=public_der, enrollment=enrollment,
    repository=repository, expiry=expiry, required_until=required_until,
    prior=prior, allow_open=allow_open)
```

1. Preserve the deployment directory tree for the verified modules. Host input paths are pathlib.Path objects. Keep only HistoryCrypto.class in the isolated JVM class directory. Supply its pinned SHA-256. The existing WI062 key enrollment tuple and 44-byte public DER are PC inputs. Never reset the enrollment. The sibling receipts path must be new. Both sides supply the exact WI058 prior mapping, including the 15 snapshot digests, prior repository ID and exact listing hash. The required coverage horizon and expiry are Unix seconds and must outlast the use of every affected backup and unresolved hold. The 30-day initial review date cannot determine the ledger expiry.
2. Keep `/usr/bin/python3 -I -B -S`, no optimization, real and effective UID 0 and core limits (0, 0). `point_link.preflight(java, classes, class_sha256)` is also callable independently before service interruption. It checks paths, ownership, permissions, class content, package origins and SDK imports without a cloud request. The WI059 storage code does not test for an enabled site. This integration uses one no-site process. It temporarily appends only /usr/lib/python3/dist-packages after checking root ownership and permissions, without executing site initialization or .pth files. It removes that path around the WI070 replay and restores the original path on exit. Imported SDK modules remain in memory. This is path control, not separate process isolation. WI068's earlier recommendation for a separate site-enabled process would remain necessary if a site-enabled worker were used. No WI063/065/070 flag or execution guard was changed.
3. The WI070 publisher receives roots, db_digest, seal, live_read, fence and replay by keyword. Verify all six fixed roots under the current exclusive lock. Supply members from trusted WI069 B1 inventory and the independently bound WI056 marker bytes. Compare the DB binding SHA against WI070, the exact live initial ledger and its head, all public names, lengths and digests, and the only allowed private marker. WI058 validates the release, DDL, DB and complete source inventory. The encrypted initial body budget reserves 172 bytes for the history object. The combined ceiling is 12,000,000,000 bytes before metadata. Work and history-claims are exclusive new 0700 directories named point-work and history-claims under /var/lib/atstudio-b2-cutover. The restic budget ranges from 1 to 7,200 seconds. Include supervision beyond the restic deadline.
4. WI070 performs actual local replay through its callback before OPEN. Require the independent PC allow_open(receipt_digest, db_digest) to return literal True only after its release checks. The owner compares both results, checks epoch 1 and enforces live runtime checks. A handshake response alone never establishes a successful release. Use the protected WI066 pending index and its separate digest for read-only reconciliation of uncertain writes.

## Commands and evidence

Windows main 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 with prior and concurrent work. Python 3.14.3, JDK 17, Windows PowerShell and the WI058 pinned Windows restic. Run `python -I -S -B scripts/deployment/b2_cutover_host/point_link_test.py` from repository root. Ignored build/WI-20261213-ATS-071/paired.log recorded 4 tests passed in 57.198 seconds, exit 0.

| Check | Result |
|---|---|
| Binary pipe and publication | 19 messages, two OS pipes, real Windows CurrentUser protection and local encryption, ten synthetic restic objects totaling 75,628,502 bytes, one 172-byte ledger, source B1 metadata preserved, four fresh challenge signatures, independent replay callback before OPEN |
| Wire limits | Canonical framing and partial writes passed. EOF, wrong framing, malformed lengths and over-budget sizes held. Exact remaining capacity accepted |
| Media binding | Synthetic lists of 1, 3 and 423 public files plus the private marker. Missing, changed or additional files and wrong marker refused |
| Trust checks | Synthetic UID and regular file or directory modes tested, group and other write access, symlink and non-root refused. Windows refused the Linux entry. Mismatched plan blocked before a storage write |

The test exercised the exchange with the real PC peer, mock object service and synthetic replay validator. The full Linux factory, real package permissions, site import behavior, real services, actual MySQL replay, SSH transport, current media and provider behavior remain MA checks. No production durability, price or runtime result follows from these tests. Test processes and temporary directories were retired. WI071 writes were limited to the three linked modules, ignored test output and this report pair.

## Rollback and references

Do not duplicate an ambiguous upload, enrollment or OPEN. Preserve claims, references and all objects. Hold both generations offline on post-admission uncertainty. A lost source during OPEN still prevents safe restoration. WI072 owns the joined review.

Injected via .claude/config/context-injection-rules.json for pg. Tier 0 core-principles, development-standards, documentation-standards and glossary. Tier 1 security-policy, quality-gates and access-control-policy. Tier 2 AGENTS.md, docs/index.md, React guidance, ADR-20261212-001, REQ003–006, WI029/032/033/038, [WI065](WI-20261213-ATS-065-evidence-pack.md), [WI066](WI-20261213-ATS-066-evidence-pack.md), [WI068](WI-20261213-ATS-068-evidence-pack.md), WI069 and WI070 host contracts.
