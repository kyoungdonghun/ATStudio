# Evidence Pack · WI-20261212-ATS-029

2026-12-12 KST · pg · Windows · main 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 with shared changes. [Handoff](WI-20261212-ATS-029-handoff.md) and [approved requirement](../user/REQ-20261212-ATS-006.md).

## Summary and scope

- [x] Reproduced silent acceptance of a pending cleanup row in a frozen SQL fixture, an unfinished Java capture and an estimate that ignored approved slow transfer limits. [Original ZIP probes](../../build/WI-20261212-ATS-029/before.log).
- [x] Corrected the observer, independent signer and focused tests. WI028 owns the capture hooks that call these helpers.
- [x] Exercised admission with synthetic object and process interfaces, local OpenSSL, the WI020 release and an isolated Windows MySQL instance. Preserved the original worker ZIP and production boundaries.

## Reference documents

Injected via the handoff under .claude/config/context-injection-rules.json for pg, security and backup review.

| Tier | Pointers and purpose |
| --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md for approval, code, documentation and terminology |
| 1 | docs/policies/{security-policy,quality-gates}.md for protected data and checks |
| 2 | docs/index.md, REQ-20261212-ATS-006, WI-20261204-ATS-001 and WI-20261212-ATS-001/011/012/014/016/020–027 for the historical pilot, trial and approval boundaries. [WI020](WI-20261212-ATS-020-evidence-pack.md), [WI024](WI-20261212-ATS-024-evidence-pack.md), [WI025](WI-20261212-ATS-025-evidence-pack.md), [WI026](WI-20261212-ATS-026-evidence-pack.md) and [WI027](WI-20261212-ATS-027-evidence-pack.md) identify the release, cleanup gap, worker, signer and receipt owners. scripts/deployment/{backup,b2_nginx.py}, scripts/validation/synthetic-full-restore and src/main/resources/schema.sql establish implementation scope. |

## Evidence pointers

Checkout SHA-256 under scripts/deployment/backup/b2_native.

| File | SHA-256 |
| --- | --- |
| b2_observe.py | 61959297f74d0e8adc317d11e86e7b058927ce32b7728f15346940eda527eaaa |
| b2_witness.py | 37a3d9f1548729c6470ea42c91ed47aa62d29d6982997b9d17d1c0afdf4d052b |
| test_b2_observe.py | 52903211e44a156d7e0ac195cb477b58b3df58375267bf91a6adeba4ba863e19 |
| test_b2_observation_paths.py | 9f0d7f51d3bf50a3ff049e9d1ed5bf10b91aa50c2a950386fc2d31a9a2fa5c3c |

- b2_observe.py, verify_dump_erasure and verify_erasure. Compare the singleton open control head with the ledger, require no pending cleanup, canonical UUIDv4 trial members, a seal for pilot members and no closing or excluded member. Check both SQL queries and parsed dump rows. The frozen copy matters because live cleanup could finish between the dump and the next query. The observer uses one descriptor for the nonblocking shared POSIX ledger lock and bounded read. B2TrialExclusions.java and B2TrialWorkGate.java define the fingerprint and startup constraints.
- check_media_idle and verify_dump_erasure. Require DONE for storage mutations in this candidate. StorageCaptureReferences.java considers every other state a potential source of optional files, including FAILED. This conservative admission decision can block a day pending offline reconciliation. Existing audio work checks include the outstanding claim token.
- check_continuity and mailbox_history. Match StorageContinuityGuard.java content, checksum, exact present pins and private-root binding. Compare Java request/claim bytes, response digests and terminal marker/receipt evidence. StorageCaptureMailbox.java writes release.json or abort.json. The former state.json glob could succeed without checking a capture.
- storage_grace, storage and estimate_seconds. Check the next calendar day, 03:00 KST launch minute and monotonic grace before storage probes. Bound page count and helper output, reject incomplete listings and cross-owner ACL samples. Require Restic v2, exact listed snapshot identity and a bounded member read. Apply configured transfer rates and account for dump, references and manifest allowances. The estimate retains the historical time coefficients and does not measure actual provider performance.
- b2_witness.py, previous_history and issue. Check the independent Ed25519 key pair, revalidate all earlier signed ledger prefixes against the initial pin, and recheck issue time and output bytes. The worker checks canonical UTC serialization of a 02:51–02:59 KST issue and the existing 2,400-second freshness limit. Preserve all partial issue records for reconciliation.

## Commands, outputs and tests

Focused Python equivalent of the test skill, Python 3.14.3, OpenSSL 3.5.5, MySQL 8.0.45. From checkout root.

~~~powershell
python -I -B -m unittest discover -s scripts/deployment/backup/b2_native -p 'test_b2_obs*.py' -v
python -I -B scripts/deployment/backup/b2_native/test_b2_observe.py --synthetic-mysql
Get-FileHash build/WI-20261212-ATS-025/b2-daily.zip
~~~

- [Source run](../../build/WI-20261212-ATS-029/observer-final.log) passed 13/13, zero skips. Verified the existing WI020 JAR and 152 assets, seven actual schedule-derived capture IDs, signed history over seven synthetic days, prior archive corruption, date and signature negatives, synthetic ACL mismatch and exposure, wrong predecessor listing, low transfer rates and pending mailbox cases. Temporary keys and local trees were removed.
- [Disposable MySQL](../../build/WI-20261212-ATS-029/mysql-01.log) passed. windows_roundtrip.database used loopback with a new datadir under this WI, checked its identity and removed it after shutdown. The harness replaces inherited defaults with the fixture defaults file and substitutes Linux monitor/runner, ledger and detached witness. Validated 52 tables, an empty 96,176-byte dump and a 96,704-byte dump with a synthetic user, uppercase trial key and DONE mutation. Live reads and parsed dumps both rejected a FAILED mutation, invalid UUID, closing member, pending cleanup and an excluded member with matching DB head.
- [First capsule check](../../build/WI-20261212-ATS-029/packed.log) failed an incorrect source-byte equality assumption. WI028 deliberately inserts a direct-CLI guard. The [corrected check](../../build/WI-20261212-ATS-029/packed-02.log) required exactly one guard and exact remaining LF-normalized bytes. Built package.package() in memory, extracted to a temporary directory, placed it first on sys.path, imported b2_observe and checked its module path, EFFECTIVE_MODE and signer exclusion before running the same 13 tests via unittest.defaultTestLoader.discover. All passed with no skips. Temporary extraction removed. The tested packed observer SHA-256 was d0e3fac50216cad36e0598006bbfbbcbfcb38220e949836e4eef2d2af5f06ce6. The signer came from its separate source. WI031 owns the final combined artifact. The existing WI025 ZIP hash before and after was 6aad3b67ddc18c174f1f90ef66b6bdb992c882d9ada24793a4726bd192c576af.

## Risks, rollback and follow-up

The tests used synthetic S3 and Restic replies. No external route, credentials, live service, real deletion history, installed timer, Linux ownership, POSIX lock interoperability, cgroup, independent archive host, delivery or restore was verified. Two anonymous denial samples cannot establish privacy for all objects. Rehearse actual resource use and grace before commissioning. Withhold this unarmed candidate to roll back local preparation. Preserve all prior archives, controls, claims and receipts. WI031 should verify the combined distribution and report remaining commissioning work separately.
