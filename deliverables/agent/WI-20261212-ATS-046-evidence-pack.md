# Evidence Pack — WI-20261212-ATS-046

2026-12-12 KST · pg · Windows Python 3.14.3 · main `0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81` with shared worktree changes. [REQ010](../user/REQ-20261212-ATS-010.md) · [Handoff](WI-20261212-ATS-046-handoff.md) · [Korean summary](../user/WI-20261212-ATS-046-summary.md)

## Summary and DoD

- [x] Independently reproduced split journal commits, missing disk enrollment, month rollover and approval validation failures on the exact WI042 ZIP.
- [x] Preserved WI042, staged a separate PC ZIP with a disabled preview, and passed 11 review tests plus 15 original tests on the revised archive.
- [x] No network, real credentials, mail, installation, activation, operational data, charges or Git writes. The WI041 publisher exercise uses synthetic state. Joint WI047 acceptance is separate.

## Reference documents

Handoff context under .claude/config/context-injection-rules.json for pg, security and reliability review.

| Tier | Inputs and use |
| --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md for scope, implementation and evidence |
| 1 | docs/policies/{security-policy,quality-gates}.md for data custody and negative tests |
| 2 | docs/index.md, REQ010, December 12 WI001, 020, 021, 024, 028–044, evidence-pack-standard, access-control-policy, eval-report-template for previous approval, timing and reporting |
| 2 | scripts/deployment/backup/{b2_native,b2_rehearsal,successor,daily_native,b1_final,b2_evening,b2_evening_pc}, WI036 and WI041–043 inputs. [WI038](WI-20261212-ATS-038-evidence-pack.md) PC adapter, [WI041](WI-20261212-ATS-041-evidence-pack.md) signer and worker and [WI042](WI-20261212-ATS-042-evidence-pack.md) original monitor for direct comparison |

## Evidence pointers

| Artifact | SHA-256 |
| --- | --- |
| Original [WI042 archive](../../build/WI-20261212-ATS-042/b2-evening-pc.zip) | `92183dc82763f0338c22a05340fae4d34ab61b9d96b5d6454b8e4e452d2354b9` |
| [Original source snapshot](../../build/WI-20261212-ATS-046/wi042-source.zip) | `11aae63e564a5667c27ff95a9e6e3a7e2018f1bb4a545081eff8b5d5ef962b4a` |
| [Revised PC library](../../build/WI-20261212-ATS-046/b2-evening-pc.zip), 32,197 bytes | `2253473e9fbfc42e5c489957ab6950a1e3e8a4e3ccdd882779fed68c29f3e734` |
| [Disabled preview](../../build/WI-20261212-ATS-046/preview.json) | `3e8b667be8e9bd04124dfcfa731c62524aca3734cb5549c24cb04278f2f4e562` |
| [Monitor](../../scripts/deployment/backup/b2_evening_pc/evening_monitor.py) | `456dfd5e7bab4f1aa32ff9d185f852d6529e19e656ee3666903548cd20aeaa9f` |
| [Handoff](../../scripts/deployment/backup/b2_evening_pc/evening_transfer.py) | `57ada140c6077dc2bff19b67b21a3c8361e60ce6d484120c9d7ceba78293e46e` |
| [Alert transport](../../scripts/deployment/backup/b2_evening_pc/evening_transport.py) | `befc38352fa0bfa2ffbaf4aead85420ca2dd24e8bd611b83db41a717bdc6d1e3` |
| [Builder](../../scripts/deployment/backup/b2_evening_pc/prepare.py) | `329189558408484edeaf2affb024a21892843fae4e0120c991e7b17e57d5a7ed` |
| [WI041 exercise](../../scripts/deployment/backup/b2_evening_pc/exercise.py) | `7ae0206484c6b7fc530286ab870281f5eac979d1de9e49e061de6992ad589b8b` |
| [Review tests](../../scripts/deployment/backup/b2_evening_pc/test_review.py) | `8908c44068183c6535368b4a3c6be9875ea8eb98dc827e9c71f1b71aa6fbff6c` |
| [Integration contract](../../scripts/deployment/backup/b2_evening_pc/README.md) | `5879c1510292d31dccd5d0558b2c09f8c6f5f796529f51495a25c679068fc0e6` |

The new public monitor uses the WI038-derived private base for import, verification and reports. Each accepted packet, observation, first claim and authenticated journal tag commit together before any sender call. Receipt inserts never replace. Ambiguous post-submit updates leave a durable consumed claim. The current KST billing month is checked again after authorization. The policy rejects invalid or unordered dates, zero IDs and pre-December 13 references. The fixture uses REQ-20261213-ATS-999/WI-20261213-ATS-999. Both persistent journals require explicit first enrollment and reject empty replacements on normal startup.

## Commands and tests

The original builder check matched WI042 before edits. The first revised build omitted `--check` in WI046. The subsequent check matched both revised outputs in memory. Reproduction from repository root follows.

```powershell
$lab = 'scripts/deployment/backup/b2_evening_pc'
python -I -S -B "$lab/prepare.py" --first 2026-12-29 --check
python -I -S -B -m unittest discover -s $lab -p test_review.py -v
python -I -S -B -m unittest discover -s $lab -p test_evening.py -v
```

- [Baseline](../../build/WI-20261212-ATS-046/baseline.log) on WI042 passed two of seven methods. Denied SQLite inserts left B2_ORPHAN_RECEIPT and B2_OBSERVATION on restart. The original implementation also accepted an empty replacement database, submitted to a mock after a month change, and admitted six invalid approval subcases. Those three failing methods contributed eight assertion failures. Power-gap exhaustion and conflicting late receipts passed.
- [Focused](../../build/WI-20261212-ATS-046/focused.log) passed the same seven methods. [Expanded](../../build/WI-20261212-ATS-046/reopen.log) passed **11/11** in 0.392 s including disk reopen, uncertain acknowledgment, altered status, handoff identity drift, overlapping callbacks and signed failure after an earlier alert.
- [Original tests](../../build/WI-20261212-ATS-046/wi041.log) passed **15/15** in 25.745 s. WI041 signer and worker hashes remained pinned in exercise.py. Seven synthetic dates from December 29 through January 4 used local OpenSSL, temporary Ed25519 keys, isolated child processes and a projected publisher packet. All callback transport was synthetic. The tests used no Java or frontend scope.

## Risks and rollback

Keep the WI042 records separate. Withhold the new ZIP and preview on any inconsistency and preserve the journals, consumed attempts and logs. No service rollback is needed. The PC library requires a protected caller, one writer, independent enrollment and continuity checks. Local tags cannot detect rollback of an entire valid database. Actual execution bridges, private ACLs, scheduler availability, TLS, independent ledger custody, billing approval, provider delivery, backup creation and restore remain unverified in this WI. WI046 blocks no item in its original handoff. WI048 owns combined candidate acceptance.
