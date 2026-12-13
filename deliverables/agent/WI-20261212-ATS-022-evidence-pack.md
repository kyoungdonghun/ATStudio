# Evidence Pack · WI-20261212-ATS-022

SE · 2026-12-12 KST · Windows, main at 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 with concurrent working changes. [Handoff](WI-20261212-ATS-022-handoff.md) · [Approval](../user/REQ-20261212-ATS-004.md) · [Summary](../user/WI-20261212-ATS-022-summary.md)

## Summary and scope

- [x] Two independent synthetic restic round trips with two fresh loopback MySQL 8.0.45 instances per run. Source and restored instances have different server UUIDs and separate verified data directories. Source stops before restore.
- [x] Compare every table definition and row multiset before replay. Exercise the latest independently transferred exclusion ledger against a pre-withdrawal backup. Test failure paths and disposal.
- [x] Repeat with every table populated, including pricing, payment, settlement, attachment and pending file cleanup records. Preserve that queue without processing it.
- [ ] No remote or historical backup access, provider operation, real payment, mail, user data, application startup, schedule installation or operating approval. WI023 covers the separate application and playable-media fixture.

## Reference documents

Injected references per the handoff and .claude/config/context-injection-rules.json for SE, local recovery tests.

| Tier | Pointers |
|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md |
| 1 | docs/policies/{security-policy,quality-gates}.md |
| 2 | docs/index.md current entry, REQ-20261212-ATS-004, WI-20261212-ATS-001/011/012/014/016/020 and WI-20261204-ATS-001 evidence, scripts/deployment/backup, scripts/validation/synthetic-full-restore, scripts/deployment/b2_nginx.py, src/main/resources/schema.sql |

## Evidence pointers

All three new scripts are under [synthetic-full-restore](../../scripts/validation/synthetic-full-restore/). No prior fixture, production code, pilot pin, historical receipt or shared build output was edited.

| File and location | Purpose | Observed SHA-256 |
|---|---|---|
| b2_ledger_roundtrip.py lines 27–101, 103–215 | Fresh offline Gradle testClasses, artifact match, private sessions, exact snapshot, independent authority, replay and closure | d44419c321651bfb9b1e7f5a4f8a52bd0609227d74226308a1a112da6d169f62 |
| b2_populated_roundtrip.py lines 22–77, 79–146 | Additional 19 synthetic rows and two private files, FK checks, second capture and restore | 0fd9debd62b374e5cebe900442fe1be301fb122012be77e77bd8a2f3fa13f317 |
| test_b2_ledger_roundtrip.py | Negative tests for ledger, files, SQL, FK and queue checks | ef01ab9d06b80490d12757b7668e23d88a23ff22ae23a1e9bdbe7d48c0d8af9b |

Both runs verified the [WI020](WI-20261212-ATS-020-evidence-pack.md) backend SHA-256 `ba55fa39ef11404673ce8e7d9067e807206e58d029fd10c8efde86ad8d8e9f75`, all 751 current compiled main classes byte-for-byte and the embedded schema against source SHA-256 `582e467cb43f5bdc356eb7d4709facf6d5e81f2f6b1051a3aef97dcd71705eca`. Gradle used offline B2 mode with dedicated output and project cache, no build cache and forced compilation. The [unchanged Java fixture](../../src/test/java/com/atstudio/atstudio/service/B2TrialErasureMysqlFixture.java) SHA-256 was `6ed26e2cae0f7ac9e81e863f39c816ebb824723ba852279ec0feffc4d3eac60a`. Its required WI012 parent layout exists only inside each WI022 temporary tree. [Windows helpers](../../scripts/validation/synthetic-full-restore/windows_roundtrip.py) provided the loopback, datadir and subprocess guards and the restic 0.19.1 pin `b0dd1fd21eea5d8fe1325f55f7118213c21f36de8a261e04c0624a5ab9fd7830`.

## Commands and tests

From the checkout root, run sequentially using Python 3.14.3, JDK 17, the above local tools and cached Gradle dependencies. No target, repository or credential arguments are accepted by either rehearsal.

```powershell
python -I -B scripts/validation/synthetic-full-restore/b2_ledger_roundtrip.py
python -I -B scripts/validation/synthetic-full-restore/b2_populated_roundtrip.py
python -I -B -m unittest discover -s scripts/validation/synthetic-full-restore -p test_b2_ledger_roundtrip.py -v
```

Both end-to-end runs passed on the first attempt. Both used a new repository, exact snapshot ID, restic check --read-data, restore --verify, manifest and SQL byte checks before import. The re-dumps have different raw digests. [compare_sql](../../scripts/deployment/backup/online_restore.py#L96) compares executable tokens and row multisets, ignoring ordinary dump comments and only the documented redundant utf8mb4 charset spelling in DDL. Each table also has a hash over sorted row digests and their multiplicities.

Ignored evidence in [build/WI-20261212-ATS-022](../../build/WI-20261212-ATS-022/) includes per-table counts and hashes, per-file digests, original and re-dump digests and disposable snapshot IDs. Random fixture identities and timestamps change those values on reproduction.

| Log | Observed result | Log SHA-256 |
|---|---|---|
| run-01.log | 52 tables, 33 populated, 46 rows, four public and two private files, source withdrawal, replay, closure, disposal | d03476a11be60def166fa573086412facd147bf9ffa2d0bad0d73b4e4276f480 |
| populated-01.log | 52 populated tables, 65 rows, 104 FK columns checked on both sides, zero orphan references, four public and four private files, disposal | db14e85248fca51b8751147d16a560029b08ae0ef14c5cf177da5687d2e6b17a |
| unit-02.log | Python unittest 4 passed, 0 failures or skips, including a simulated orphan and missing queue. Earlier unit-01.log covered the first three tests only. | 28008f7f3f2390d2631dda002bcd5acc23f0f4b33ef78cdbac6347adf641a2ea |

The first backup captured the enrolled pilot before withdrawal. After withdrawal the source DB head and member fingerprint bound the independently retained ledger advancement. The old valid ledger was rejected against this newer witness. The restored DB still held the old head and member before replay. WI012 tested malformed and missing authority, stale head, pre-enrollment rollback, startup refusal and a simulated unresolved billing key. The fixture resolved that synthetic hold explicitly, then replay removed the withdrawn user and three owned files, preserving the shared image and both track sentinels. No provider call occurred during replay. Separate closure fault injection exercised a local billing double and final reconciliation. Both trial membership and pending-file tables ended empty.

The second backup used WI012 prepare only. Price choice, billing agreement, order, refund, receipt, settlement, audit, subscription and attachment records remained synthetic database rows. The pending private file and queue row survived import together. This fixture deliberately never opened the application or drained the queue.

## Risks and rollback

Both sandboxes were removed after subprocess shutdown. The final measured tree sizes before disposal were 218,347,279 and 218,357,356 bytes, respectively. They are not peak disk or production sizing estimates. Only dedicated build products and evidence remain. Withhold the new scripts to roll back this local rehearsal. No live reversal applies.

The ledger witness was held separately from the snapshot on the same Windows machine. This does not prove external custody, independent disaster recovery, protection against joint rollback, actual retention or operability of a live recovery point. The six WI012 files contain sentinel bytes. The raw SQL dump still contains pre-withdrawal state until sandbox disposal. Real restores must protect this material, establish the newest trusted authority independently and keep ingress and outbound jobs closed until reconciliation. Do not open the intentionally pending second fixture. Independent review is WI024.
