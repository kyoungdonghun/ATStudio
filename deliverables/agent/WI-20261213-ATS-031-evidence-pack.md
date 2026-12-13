---
version: 1.0
last_updated: 2026-12-13
project: ATS
owner: re
category: evidence-pack
status: stable
related_wi: WI-20261213-ATS-031
dependencies:
  - path: WI-20261213-ATS-031-handoff.md
    reason: Offline scope
  - path: WI-20261213-ATS-029-evidence-pack.md
    reason: Corrected local B2 candidate
---

# WI-20261213-ATS-031 offline rehearsal archive

## Change summary and scope

The new private lab archive carries the corrected WI029 application. Windows local reconstruction, four in-memory definitions and tamper checks passed on 2026-12-13 KST at main 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 with existing edits. **Operational backup compatibility remains unverified.**

- [x] Verified WI019 and WI007, both candidate manifests and all 153 files per release, then assembled the successor from exact bytes in a new directory.
- [x] Preserved the eight other fixture files and original package sources. The existing daily worker was checked as opaque bytes. No host operations, installation, guest, private input, credentials or remote activity.

## Reference documents

Injected pointers per WI031 handoff and `.claude/config/context-injection-rules.json` for re, testing.

| Tier | References | Purpose |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope and evidence |
| 1 | docs/policies/{security-policy,quality-gates}.md | Artifact isolation |
| 2 | docs/index.md, docs/standards/evidence-pack-standard.md, REQ-20261213-ATS-002 through 004, December 12 WI020 and December 13 WI007, WI019, WI020, WI028, WI029 | Historical seals, receipt, new candidate |
| 2 | scripts/deployment/backup/{b2_field_pack,b2_field_payload,b2_field_host,b2_field_db,b2_native,b2_rehearsal,successor} | Offline assembly and remaining release dependencies |

## Evidence pointers

Added `scripts/validation/verify_b2_wi031.py`, this record and `deliverables/user/WI-20261213-ATS-031-summary.md`. All generated files live beneath `build/WI-20261213-ATS-031/` in `lab.zip` and its checked `offline/` tree. The latter preserves the original relative layout for resolution inside the isolated copy. Keep the ZIP and tree private. Neither is an installer.

| Artifact | SHA-256 |
|---|---|
| verify_b2_wi031.py | 9fb1ef1d71451cd46bac6cfa9ba2743b78cc157939fcec521556e754043a0e23 |
| Original b2_field_pack/pack.py | f1e95a24dcba9bc8e6850031d067748f556e9c292a6cff01a158e687d2bbe9f4 |
| Original WI019 lab.zip | 3ca35a8138ee5fc190c2a284c2247ecb38d05584d26f905ac8df366ce660fe0f |
| Original WI007 synthetic.zip | 4d0ed79adc25f7bc9397d36ea81021d5a857630265a85865de8335f9eb86a92d |
| December 12 WI020 manifest | 91476bd94b8a05fd8c316bb750471700864e3741b8bff4f665e8ba8d499930d6 |
| December 12 WI020 JAR | ba55fa39ef11404673ce8e7d9067e807206e58d029fd10c8efde86ad8d8e9f75 |
| December 13 WI029 manifest | 6c576385fe333a59d43a96a49856732e620c1b41d1fa0f596c06b0393fb661f1 |
| Corrected application, 70,622,475 bytes | bb81652fbfc09fecc6a142a6bc54742f1b8786a5f8506254b22c24e209eb42f2 |
| Unchanged b2-daily.zip, 387,216 bytes | a3348a68091192c1f84d7e80eac0800fb3b2a929b547fd9c72f563eaa9f4a87a |
| New synthetic.zip, 71,527,414 bytes | cc690323a46add450835bcb6b85dc1554a4b0a2efb0d7358f86e6f057ad06c7e |
| New lab.zip, 71,648,974 bytes | c60d7ecd68b6af7cf15be2212bc562974033c1a218c73ec462ffc20e5c432332 |

## Reproduction and results

On Windows with Python 3.14, run from the repository root. `--build` requires the WI031 directory to be absent and creates files exclusively. Use `--check` for repeatable read-only reconstruction against the retained inputs. The script verifies the original pack helper before loading its offline routines. It blocks subprocess and network operations and never invokes the host supervisor.

```powershell
python -I -B -S scripts/validation/verify_b2_wi031.py --check
```

- The first `--build` passed. The final checker also reads the nine expected inner digests from the independently checked seal for negative controls. Two `--check` runs reproduced all bytes. No failed builds or reads.
- Original archive re-encoding matched WI019. Of 1,035 JAR entries, only `BOOT-INF/classes/com/atstudio/atstudio/service/PlaylistService.class` differed. All 152 UI files were identical. Among nine synthetic members only app.jar changed. The JAR and both ZIPs grew by 16 bytes.
- Independent ZIP CRC and metadata comparison found exactly five changed outer members among 14. Besides the fixture only the copied size and SHA-256 fields changed at `b2_field_payload/seal.py:8,9,11`, `b2_field_host/envelope.py:19,23`, `b2_field_db/db_smoke.py:31` and `b2_field_host/phases.py:20`. The checker verifies exact original lines, derived bytes and fixed successor digests. All original modules remain unchanged.
- Verified the isolated tree before and after loading the reviewed modules. Rendered the slice, file worker, DB and app units in memory. Separate offline comparison repeated the December 13 WI020 rendering with all allowed extra mounts. All four definitions matched the saved files and file events from `build/WI-20261213-ATS-020/01/result.json` SHA-256 `d32f0254fe5e707851e9b99a00fe614cdf424458adb3e7da198a9367f219dff2`. No new Ubuntu verification occurred.
- Thirty negative controls failed closed. Four inventory cases covered missing, duplicate, extra and traversal names. Malformed ZIP, truncated data and conflicting old identity each failed. Fourteen outer and nine inner altered member digests failed.

## Remaining dependencies and rollback

Keep the scheduled B2 worker and candidate pairing on hold. The existing source still checks the previous release in `scripts/deployment/backup/b2_native/b2_observe.py:29,137–138`, `b2_rehearsal/prepare.py:16,25,68–85` and `successor/plan.py:26–27,132–133`. The worker was never opened or changed here. A separately reviewed operational chain must account for the new release identities, actual worker packaging, activation and PC receipt checks. This archive supplies no evidence for live capture, restoration, schedule continuity, database import, target startup, provider calls or B1 rollback. If any digest or prerequisite changes, withhold this local copy and retain the original evidence. No operational rollback applies.
