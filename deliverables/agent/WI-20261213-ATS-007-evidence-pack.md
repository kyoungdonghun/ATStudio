# Evidence Pack — WI-20261213-ATS-007

2026-12-13 KST · se · Windows Python 3.14.3 · main 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 with pre-existing changes.

## Summary and DoD

- [x] Built a synthetic 52-table input from WI020 and WI023 following WI006. Reused WI047/03 worker ZIP and its backup_protocol and online_restore modules.
- [x] Verified a local restic backup, restore, SQL re-import and exact WI023 population. Repeated the file algorithm separately. Tested missing, conflicting, altered and failed states.
- [x] Shared pins and lab contract with WI008. Host execution remains unverified. No remote access, installation, pre-existing DB or user media, production change, Git write, QEMU, billing or messaging.

## Reference documents

Injected [handoff](WI-20261213-ATS-007-handoff.md), se, local synthetic implementation, .claude/config/context-injection-rules.json.

| Tier | Pointers |
|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md |
| 1 | docs/policies/{security-policy,quality-gates,access-control-policy}.md |
| 2 | docs/index.md, [REQ002](../user/REQ-20261213-ATS-002.md), evidence-pack-standard, eval-report-template, December 12 WI001, 020–021, 023–024, 028–049 and December 13 WI001–003, [WI006](WI-20261213-ATS-006-evidence-pack.md). See handoff for backup modules, WI036 and 041–043 build pointers. No frontend changes. |

## Evidence pointers

[New sources and contract](../../scripts/deployment/backup/b2_field_payload/) · [local ZIP](../../build/WI-20261213-ATS-007/synthetic.zip) · [Korean summary](../user/WI-20261213-ATS-007-summary.md). Exact source dependencies in build.py PINS. Member hashes and lengths in seal.py FILES.

| Artifact | SHA-256 |
|---|---|
| synthetic.zip (71,527,398 bytes) | 4d0ed79adc25f7bc9397d36ea81021d5a857630265a85865de8335f9eb86a92d |
| app.jar | ba55fa39ef11404673ce8e7d9067e807206e58d029fd10c8efde86ad8d8e9f75 |
| database.sql | c6a6972dbc0c42f133642730a38bc01afb5d2a4e64bdca25776ad5580c49b007 |
| b2-daily.zip | a3348a68091192c1f84d7e80eac0800fb3b2a929b547fd9c72f563eaa9f4a87a |
| build.py | 3193f1bb568b970f48b012269f53ff09b82c378745b30cc97b5733cadde74fe9 |
| replay.py | 49ac81dd2eddb25fc8d50c63f35251264fb4a5b6d8a392f93f77243e95574245 |
| roundtrip.py | b848728227933f1a24f5838be17eeeba0d1397e7382e85556e171de1ba02a454 |
| seal.py | fdb93d57aa02e56a977fdb49cf30d258b7c88d802b7c0d7d944552c5e79f939c |
| test_payload.py | f7fc4453cbdf696ba606a75cbc87390e5a9671ef67f84dd7680e60e0a7187011 |

## Commands and tests

From project root with $dir set as in README.md, local exit 0 for each.

- One-time python -I -B -S "$dir/build.py" returned SYNTHETIC_LOCAL_RESTORE_OK TABLES_52 ROWS_8 FILES_9 and the pinned ZIP digest. Two temporary independent loopback MySQL servers. The restored dump and re-dump matched under WI047/03 SQL token and row-multiset comparison with its redundant charset exception. Both generated track pairs, shared thumbnail and synthetic question attachment restored. The five public files decoded. No Java boot in this WI.
- python -I -B -S "$dir/test_payload.py" -v, unittest 12 passed, 0 failed or skipped. Includes mock tool and timeout, extra file, member and archive pin mismatch, missing and conflicting files, malformed snapshot, privilege, mount and CLI guards.
- python -I -B -S "$dir/replay.py" returned WINDOWS_SYNTHETIC_FILES_VERIFIED_9 with actual pinned Windows restic. Linux preconditions and executable remain untested. The historical 43-table native_stage was neither edited nor executed. No failed build, restore or test runs in WI007.

## Risks and rollback

The local archive is ignored by Git, unencrypted and digest-bound. New dumps can differ by timestamp. Never auto-update trust pins. Preserve evidence and stop use on conflict. Roll back by withholding these files and ZIP. Local temporary directories were disposed of by their owning context managers. WI008 and independent host review must establish external controls. The Linux checker only restores files. Native SQL import, Java readiness, signing, actual daily jobs, host cleanup, real restore and B1 continuity remain outside this result.
