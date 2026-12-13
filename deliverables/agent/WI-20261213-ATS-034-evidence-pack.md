---
version: 1.0
last_updated: 2026-12-13
project: ATS
owner: qa-integ
category: evidence-pack
status: stable
related_wi: WI-20261213-ATS-034
dependencies:
  - path: WI-20261213-ATS-034-handoff.md
    reason: Last local compatibility check
---

# WI-20261213-ATS-034 local handoff and PC compatibility

## Summary and scope

2026-12-13 KST, Windows, main 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 plus prior working changes. The WI033 worker passed the existing synthetic transition and PC scenarios against a simulated seven-day period. **Actual VPS and PC operation remains on hold.**

- [x] Verified the exact WI029 manifest and all 153 file digests, the WI033 observer JAR constant and all three WI033 artifact pins.
- [x] Staged only test copies beneath `build/WI-20261213-ATS-034/`. Original checkers, registered pins, worker archives and earlier evidence were unchanged. No deployment payload produced.
- [x] Added this record, `deliverables/user/WI-20261213-ATS-034-summary.md` and a separate WI034 paragraph in `deliverables/user/REQ-20261213-ATS-004.md`.

## Reference documents

Injected via WI034 handoff and `.claude/config/context-injection-rules.json`, qa-integ, testing.

| Tier | References | Purpose |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Quality, evidence and scope |
| 1 | docs/policies/{security-policy,quality-gates}.md | Isolation and redaction |
| 2 | docs/index.md, docs/standards/evidence-pack-standard.md, REQ-20261213-ATS-002 through 004, December 12 WI045–048 and December 13 WI003, WI029, WI031 and WI033 | Candidate and historical handoff identities |
| 2 | scripts/deployment/backup/{b1_transition,b2_evening_integration,b2_link,b2_field_host} | Local transition, transport and probe checks |

## Evidence pointers

All short paths below are relative to the new WI034 build directory. `check.py` verifies fixed original source digests before staging. Exact single-match replacements specify only local directories, test artifact hashes and the derived staged harness hash. It keeps the original process, fixture, worker-origin and verification checks. The adapter, bridge tests and memory TLS helper remained byte-identical. `field.py` loads the two pinned probes for local archive predicates only, blocking subprocess and network activity.

| Input or local file | SHA-256 |
|---|---|
| WI029 SHA256SUMS | 6c576385fe333a59d43a96a49856732e620c1b41d1fa0f596c06b0393fb661f1 |
| WI029 JAR | bb81652fbfc09fecc6a142a6bc54742f1b8786a5f8506254b22c24e209eb42f2 |
| WI033 b2-daily.zip | cc63d83eb7a86b4d42e869f83500802a2d0ee67a743e9dad97c3c24672216032 |
| WI033 b2-witness.zip | 8a2cb23d20d8a37ce92d0aabc6d86f9a7bfd55f5e49e00af89d2406efac3b1cb |
| WI033 evening_host_check.py | 3c97c4bfa0008385b064c3406a48e633684c71f553f75829152e46ad86706985 |
| WI031 lab.zip | c60d7ecd68b6af7cf15be2212bc562974033c1a218c73ec462ffc20e5c432332 |
| check.py | 3ab21a45378ebf05a36b318a96dace099c9a5fc2591022a9cf718c86ed53d175 |
| field.py | 93b011a3c0b68389c4f2b5f9d6387a111b54e8a2459b94e07323a4c895c01738 |
| stages.py | 6a0fcc635754d29418089a4e600f6462297e37a279fa9e240b5343f10adb8072 |
| preflight.py | 32c08dc08390a4b85fa993f7df2add76f96a6d8b2bd6f2fb7781b0c042b420ee |
| test_bridge.py | 8175e073b94730c2276098601f1cf379d9b49bb9eff442adfb15948d6a5f295c |
| test_pc_runner.py | 738d9c4bd075435a5ff8edbf088011258b06100b670c517a115c9c4cc3f025b4 |

## Commands and results

From the repository root the first command creates exclusive log files. Use a fresh copy of the local harness and matching inputs for another run. The field comparison can be repeated with the existing files.

```powershell
$wi = 'build/WI-20261213-ATS-034'
python -I -B -S "$wi/check.py" preflight test_bridge test_pc_runner
python -E -s -B -S "$wi/field.py"
```

| Check | Result |
|---|---|
| preflight.log | OFFLINE_ARCHIVES_MATCH 22 MEMBERS NATIVE_HOLD. The four selected B1 transition functions had matching syntax trees in WI036, WI045 and WI033. |
| test_bridge.log | 8/8 passed in 24.563 seconds. Simulated B1 retained 14 and added one under review. Seven synthetic signed pairs and seven receipts passed with 28 worker signature verifications. Reuse, unreleased state, tamper, missing date, trust and conflict controls held. |
| test_pc_runner.log | 13/13 passed in 26.669 seconds. Local TLS loopback for synthetic delivery, in-memory HTTPS for receipt checks and temporary SQLite state. Reopened state, verified all seven originals, rejected altered input and retained uncertain claims. |
| field.py | 8/8 predicates matched. Each probe accepted its own worker and rejected the other worker, missing input and signer ZIP. The two probe files differ only in the expected worker hash. |

First run succeeded with zero skips. No temporary fixture directories remained. Temporary keys, signatures and certificates were synthetic. The dates December 13–19 were simulated with controlled clocks. No real notification, signing authority, customer data or external host participated.

## Risks and rollback

WI031 carries the corrected application but retains the historical WI047/03 worker as opaque test data and its paired probe. WI031 rejects the WI033 worker if substituted. A future authorized deployment requires independently verified matching worker and probe placement, reviewed field package pins, real host prerequisites, PC custody, receipt route, approved window, B1 continuity and independent storage and restore verification. No installed schedule or active server was examined. Withhold the local copies on any drift and preserve historical inputs. No runtime rollback applies.
