# Evidence Pack · WI-20261212-ATS-026

2026-12-12 KST · SA · Windows, Python 3.14 · main 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 plus shared changes. [Handoff](WI-20261212-ATS-026-handoff.md) and [REQ](../user/REQ-20261212-ATS-005.md).

## Summary and scope

- [x] Built separate admission checks for WI020, exact predecessor inventory, pre-freeze dump eligibility and an independently archived erasure witness.
- [x] Ran positive and negative offline tests and one disposable Windows MySQL instance. Fixture datadir removed. Existing pilot files, approval and history unchanged.
- [x] Supplied separate Linux archive-side helper per controller clarification. No schedule, key provision, real message delivery, provider request, installation or production operation.

## Reference documents

Injected from the handoff and .claude/config/context-injection-rules.json for SA backup work, Tier 0 docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md, Tier 1 docs/policies/{security-policy,quality-gates}.md, Tier 2 docs/index.md, REQ-20261212-ATS-005, 20261212 WI001/011/012/014/016/020–024 and 20261204 WI001 evidence, scripts/deployment/{backup,b2_nginx.py}, scripts/validation/synthetic-full-restore, src/main/resources/schema.sql. [WI020](WI-20261212-ATS-020-evidence-pack.md) owns the pair. [WI024](WI-20261212-ATS-024-evidence-pack.md) records the queue and recovery concerns. WI025 owns assembly, WI027 owns publication.

## Evidence pointers

Paths relative to scripts/deployment/backup/b2_native. SHA-256 values are checkout bytes.

| File | SHA-256 |
| --- | --- |
| b2_observe.py | f072c960a9f9e3d904980387e1c55a7caafa3fa4f7a8c30ad03e90001e03a15f |
| b2_witness.py | 089fd9cbe7be573d183368361e7622060b8c82f896e637fbce05f1f2221f43f5 |
| test_b2_observe.py | 35eb9737df98a452192a27195801b8344212ccc109737d6aa29fa2316b3a96f9 |

- b2_observe.py:84–152 requires a pinned baseline, 14 distinct original IDs plus exactly the signed completed IDs, WI020 app.jar, TEST marker and guard classes, embedded schema hash and 152-file frontend digest. B2_MODE must be explicit in command arguments. TEST key enforcement relies on the pinned B2TestRelease startup guard. No secret inspection or provider behavior is inferred.
- Lines 153–262 enforce the fixed 52 InnoDB names, bounded in-memory SQL model before freeze, ledger syntax, chain, POSIX nonblocking shared record lock, signed witness and database head, open control row, no closing member, excluded member or pending cleanup. WI025 calls verify_erasure again around capture and publication.
- Lines 263 onward retain internal path-style endpoint checks, bucket and sample object ACL checks, predecessor member readback, bounded inventory, stable processes, mailbox, media and operations lock. The final 21 IDs come from verified history plus new capture. No extra provider listing after day seven. Two anonymous probes are samples. They do not establish every object's confidentiality.

## Commands, outputs and tests

From checkout root, using the focused Python equivalent of the test skill.

~~~powershell
python -I -B -m unittest discover -s scripts/deployment/backup/b2_native -p test_b2_observe.py -v
python -I -B scripts/deployment/backup/b2_native/test_b2_observe.py --synthetic-mysql
~~~

- [First eight tests](../../build/WI-20261212-ATS-026/observer-184150.log), then [nine including independent signer](../../build/WI-20261212-ATS-026/observer-184352.log) passed, zero failures or skips. Local OpenSSL 3.5.5 generated disposable Ed25519 fixtures. Tested signed round trip, stale/future timestamps, altered head, invalid signature, duplicate issue, prior prefix rollback, calendar, mode, inventory substitutions, SQL bounds including one million tokens, marker and asset identity. Linux ownership and permissions were substituted. Temporary keys removed.
- [Disposable MySQL](../../build/WI-20261212-ATS-026/mysql-184307.log) initialized one new private datadir with windows_roundtrip.database, verified the exact datadir and used only local loopback. Pinned schema, 52 tables, empty erasure state, real 96,176-byte mysqldump and sql_model passed. A single pending cleanup row was rejected. Shutdown and directory cleanup passed. The fixture enforces --defaults-file in place of --defaults-extra-file and substitutes LinuxRunner, LinuxMonitor and file-side ledger/witness reads. No customer data or application connection.
- The first local scaffolding command hit a Windows CP949 decode error before writing code. Retried with explicit UTF-8. An early PowerShell range selection was corrected. No failed execution was treated as a passing test.

## Independent witness contract and limits

The signer is excluded from the server capsule. On a separately secured Linux archive host, the isolated entry is python -I -B b2_witness.py, with its trusted source tree and Python imports available. No manual daily approval is built in. A separately authorized automation would maintain a fresh independent append-only latest.ledger and run around 02:55 KST within 02:51–02:59 on the seven dates. It must deliver only a completed, successfully verified out/YYYY-MM-DD.json and .json.sig pair to /var/lib/atstudio-b2-daily/witnesses before 03:00. The worker checks the date, signature and 2,400-second age on every check. A day with missing or changed evidence stops. No automatic replay, copy, archive replication or provisioning was installed.

The independent root /var/lib/atstudio-independent-witness requires separate private archive and out directories, an initial archive/initial.ledger, latest.ledger, Ed25519 ed25519.key, witness.pem and policy.json. Policy fields are approval_ref, first_day, repository_id, source machine_sha256, initial_sha256, signer_openssl_sha256 and witness_public_key_sha256. The worker only receives the pinned public key, signed pairs and the separate worker OpenSSL hash in authority.json. The signer refuses the same machine ID, reads the actual independent copy, checks the prior signature and append-only prefix, retains a daily copy, signs and verifies. A partial issue requires reconciliation. No signing key belongs on the worker or in its bundle.

The source trial ledger must be a single-link application-owned 0600 file under trusted root-owned directories outside backup, media, release, bridge and settings paths. Preserve the independent copies and latest ledger for offline replay. Machine IDs and signatures alone cannot guarantee independent storage or replication freshness. Protect that boundary and verify replication separately. Local rehearsal used two directories on one PC and a synthetic machine identity.

## Risks, rollback and follow-up

No live B2 service, systemd, Linux file locking, provider inventory, real signing authority, external key custody, delivery, alert or restore was demonstrated. Preflight adds a read-only full dump and must fit the worker start grace. Actual database size and duration remain unknown. Commission only after authorized validation of configuration provenance, current capacity, transfer, independent archive, retention, scheduler, restore and rollback. Withhold these new local files to withdraw preparation. Preserve all original approvals, receipts, claims, witnesses and history. No downstream WI is blocked by WI026.
