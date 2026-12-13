# Evidence Pack · WI-20261212-ATS-023

QA integration · 2026-12-12 KST · Windows on main at 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 with shared working changes. [Approved request](../user/REQ-20261212-ATS-004.md) · [Handoff](WI-20261212-ATS-023-handoff.md) · [Summary](../user/WI-20261212-ATS-023-summary.md)

## Summary and scope

- [x] Verify catalog reads and anonymous media ranges on the restored WI020 B2 JAR, including inactive and private access denial.
- [x] Exercise real database grants and mailbox control under local synthetic conditions. Compare a normal start with a restart from a synthetic frozen state.
- [x] Preserve historical pins, failed runs and workspace isolation. No real credentials, schedules, deployment, production data, payment, mail or real provider access were needed.

## Reference documents

QA integration under .claude/config/context-injection-rules.json. Tier 0 covers docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md. Tier 1 covers docs/policies/{security-policy,quality-gates}.md. Tier 2 includes docs/index.md, the approval and handoff, December 12 [WI001](WI-20261212-ATS-001-evidence-pack.md), [WI011](WI-20261212-ATS-011-evidence-pack.md), [WI012](WI-20261212-ATS-012-evidence-pack.md), [WI014](WI-20261212-ATS-014-evidence-pack.md), [WI016](WI-20261212-ATS-016-evidence-pack.md), [WI020](WI-20261212-ATS-020-evidence-pack.md), [December 4 WI001](WI-20261204-ATS-001-evidence-pack.md), scripts/deployment/backup, scripts/deployment/b2_nginx.py, scripts/validation/synthetic-full-restore and src/main/resources/schema.sql.

## Evidence pointers and reproduction

Run from the repository root using the existing local binaries. The runner accepts no command-line parameters. It requires JDK 17 with javac, MySQL Server 8.0, Python 3.11+ and the exact local B2, restic and FFmpeg artifacts. The observed versions include Python 3.14.3 and MySQL 8.0.45.

```powershell
python -I -B -m unittest discover -v -s scripts/validation/synthetic-full-restore -p test_b2_media_roundtrip.py
python -I -B -u scripts/validation/synthetic-full-restore/b2_media_roundtrip.py
```

- [Runner](../../scripts/validation/synthetic-full-restore/b2_media_roundtrip.py) lines 88–183 check pins, generate media, recover the exact restic snapshot and test database accounts. Lines 184–350 check HTTP, two mailbox outcomes and content. Lines 351 onward control application startup, database comparison and disposal. SHA-256 97bd78406c0ba80b43f449577d7bf9a7538816306c7fa06f423cceb958c531d6.
- [Tests](../../scripts/validation/synthetic-full-restore/test_b2_media_roundtrip.py) SHA-256 76b8187751bd5f831d7e8a11d0cee76a806d16993a35cb8e0f7b64bf13c58913. Six unittest tests passed. Cases include extra queued rows, wrong table count, missing inactive or private references, changed or missing private bytes, JDK socket checks without network connections, incorrect HTTP bodies and codes, and refusing to publish or release on a simulated readback failure.
- [Ignored receipts](../../build/WI-20261212-ATS-023/) include trial1.log through trial5.log, readonly-probe.log, readonly-lock-probe.log, restic-probe.log and tests-ready.log. Each temporary database, key, JAR copy, ledger, repository, mailbox and raw JVM log lives in its own new trial directory. Final cleanup checks require its removal.
- WI020 candidate/backend/ATStudio-0.0.1-SNAPSHOT-b2-test.jar SHA-256 ba55fa39ef11404673ce8e7d9067e807206e58d029fd10c8efde86ad8d8e9f75. Embedded schema SHA-256 582e467cb43f5bdc356eb7d4709facf6d5e81f2f6b1051a3aef97dcd71705eca. The runner requires the B2 marker and 52 unique names.
- The prior Windows helper supplies the tool paths and local server lifecycle. Restic 0.19.1 executable SHA-256 b0dd1fd21eea5d8fe1325f55f7118213c21f36de8a261e04c0624a5ab9fd7830. FFmpeg SHA-256 72a489eccd008c2ec2c0a5856c5c75bc3d8bbfa90166c4566865c246445e6aa3.

## Failure history and database boundary

Trial 1 reached the Spring Started message and the first catalog request. Before detail the connection was refused. The JVM recorded SQL grammar errors and two unclassified security denials. Their exact targets were not recorded. No later success upgrades that failed trial. A standalone disposable MySQL probe demonstrated that SELECT can read the empty storage_mutations table but SELECT FOR UPDATE fails with 1142. This is consistent with StorageMutationRecoveryService.recoverOnStartup, StorageMutationJournalService.claimBatch and the pessimistic write lock in StorageMutationRepository.findRecoveryCandidates. A Started line alone does not establish sustained B2 readiness.

Trial 2 verified a SELECT-only fixture booting with a deliberately generated local FROZEN state, followed by pre-seal abandonment, another fresh freeze and abandonment, and HTTP acceptance. The state models a restart without simulating a historical operator receipt. A second minimal MySQL probe confirmed the locking read succeeds with SELECT and LOCK TABLES on this synthetic schema, with INSERT, UPDATE and DELETE each rejected by 1142. Trial 3 passed both the frozen reader and the second, separate reader starting with no state file. These two readers see the same restored database and separate verified media trees. The frozen leg stops before the next periodic recovery pass. It does not establish that a long-running SELECT-only B2 instance is viable.

## Final observations

The source server shut down before the first restic backup. The first snapshot was 4e95eaae6cfe635c7efdbe501846630f02f36da4961490dad96fa637b3c9553f. Its eight files include the JAR, database.sql, two WAVs and their MP3s, one shared PNG and one private question attachment. All five media files decoded. The separate restored server used a fresh datadir and new credentials. online_restore.compare_sql checked the 52 tables, DDL tokens and all row values before launch and after each process. Eight rows span seven tables including the trial control. The exact population excludes queued messages, campaigns, subscriptions, orders and agreements. The strict storage audit saw seven references to six distinct files.

Both application starts used an independently created empty exclusion ledger, loopback-only listeners, the classpath configuration, generated placeholder values, SQL initialization disabled, Hibernate validation and a SELECT-capable account with DML denied. B2 mandates scheduling and official endpoint values. A non-listening socket reserved the relay port, the JDK used an isolated hosts file and the temporary JDK 17 socket guard allowed outbound Java socket connections only to the restored loopback MySQL port. Each JVM reported the guard, zero denied operations and zero logged errors. The guard is specific to this trusted local Java artifact and does not provide an OS network namespace.

The mailbox used actual private files in the disposable workspace. On a new FREEZE, REFERENCES verified both distinct track pairs, the shared thumbnail and the private attachment. The initial restart and each pre-seal trial ended with an exact abandonment receipt, ABORTED and EMPTY. Trial 4 also passed the normal release path. Trial 5 added a scoped DEBUG logger for ApplicationAvailabilityBean. Both starts reached Spring ACCEPTING_TRAFFIC before any mailbox request.

The cold reader completed another FREEZE, a fresh real mysqldump while frozen, an exact SQL comparison, REFERENCES and SEAL. STATUS confirmed PINNED before and after a second independent restic snapshot. Inventory, file lengths, restored hashes, both manifests, active sources and JAR identity matched. The ten files are the six references, dump, JAR and two manifests. Only then did the runner publish its local fixture receipt. RELEASE acknowledged the receipt digest and STATUS returned EMPTY. The second snapshot was read back without importing it into a third database. The receipt therefore retains restore_verified=false.

| Trial 5 local evidence | SHA-256 or full restic ID |
|---|---|
| First database.sql | 4d2bb9131ca6a7d9892b8994993f0cf561f9ed1a7a3177f57ed0b78f64600c8e |
| Second snapshot | ff3f904e3738a61eaa5ba50d6b29ec9128b8714125bf053f0eb07d88ad75bd05 |
| Second repository | db707a202738be5941ddcc01cdf3d573b7041177ee3efe4213472ad4ad3e5f8b |
| Second database.sql | c3c8e3a4aa06d052a2d89e111766b86517c2518422a2f091e159d2202e7ce276 |
| Captured references | 6843193bf0d8156c37a7ef7e56a3494e7422cb77bfc00ce20fff4b1aa536099a |
| Content manifest | dbccaaf52ab8106addc25c80cdaa58f2f83ec8d35af1979bb10b785901028bf3 |
| Local verification receipt | cb42d9bd8f22c3a0cd2a0cd0b517bfec68691288d6da20474da0f11bbf232b3f |
| trial5.log | fe9f2fbaa65b88bf1a99e5640b60e753e0717cd662ba5486f8b238481d9b28a9 |

Each reader returned one active track, the matching detail and instrument tag, both tag routes and the exact thumbnail. The complete 33,061-byte MP3 matched pre-backup bytes. HTTP 206 responses matched Content-Range, length and bytes at offsets 0–255, 16530–16785 and 32805–33060. The out-of-bounds request returned 416. Both inactive routes returned 404. The private API and five direct upload paths returned 401. The private root path returned 404. No browser or audible playback measurement was part of this HTTP check. Both JVMs and both MySQL processes exited, the synthetic ledger stayed unchanged and the only new file in each recovered tree was its exact local continuity ownership marker.

## Risks and rollback

This is a Windows synthetic check. It excludes native scheduling, the real storage provider, traffic, real queues, Linux ownership and durability, nginx, cost and capacity, production credentials, consent or withdrawal replay and operational restore authorization. See WI022 for independent ledger work. The second snapshot uses a test-specific Windows staging manifest without production settings. Its local mailbox receipt is unrelated to a signed operational daily receipt. No ledger substitution, privilege change or prewritten state is proposed for production. Before deployment, reconcile actual state and authority, assess the locking read requirement, ensure independent network and service isolation and validate a real recovery point separately.

Rollback is to stop using these two new scripts and withhold the local result. No service, caller, prior backup, scheduled task or installed artifact was modified. Retain failed receipts. Further independent review belongs to WI024.
