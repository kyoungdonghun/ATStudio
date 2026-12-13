# WI-20261212-ATS-042 · B2 evening witness handoff and PC monitoring

2026-12-12 KST · pg · Windows Python 3.14.3 · main `0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81` with existing shared changes.
[REQ009](../user/REQ-20261212-ATS-009.md) · [Handoff](WI-20261212-ATS-042-handoff.md) · [Korean summary](../user/WI-20261212-ATS-042-summary.md)

## Summary and scope

Seven isolated WI041 Ed25519 signer runs reached the WI041 worker verifier, the packaged payload projection and the evening PC monitor. The local synthetic suite passed 15/15.

- [x] Bind a distinct evening policy, dates, key and journal. Check the exact signed pair, protect against overwrites and preserve uncertain attempts.
- [x] Prepare disabled Windows task drafts, exact authenticated proxy locations, bounded TLS reads and an optional current-month alert adapter. Exercise offline.
- [x] Preserve existing evidence, live B1, archive inputs and Git index. No registration, installation, network access, operational private material, provider, backup, billing or external messages.

## References

Injection under .claude/config/context-injection-rules.json for pg, local security and integration work.

| Tier | Handoff inputs and purpose |
| --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md for scope, script conventions and reporting |
| 1 | docs/policies/{security-policy,quality-gates}.md for custody and quality |
| 2 | docs/index.md, REQ009, WI-20261212-ATS-001/020/021/024/028/029/030/031/032/033/034/035 and WI036–040 evidence for prior pilot, transition, PC and time rules |
| 2 | scripts/deployment/backup/{b2_native,b2_rehearsal,successor,daily_native,b2_pc}, WI036 ZIP and WI041 signer and worker artifacts for compatibility |

## Evidence pointers and artifact identity

| Artifact | SHA-256 |
| --- | --- |
| [WI041 signer](../../build/WI-20261212-ATS-041/b2-witness.zip) | `8d8dc13a4344a523ba4e9510fc93c4b71ff36b7bba2d96c2a4c31d80bb841662` |
| [WI041 worker](../../build/WI-20261212-ATS-041/b2-daily.zip) | `4ef1e795b42f3cd3004352f4b7f3ccee143056e779c3f35e1a2cc93b55c72021` |
| [WI038 adapter](../../scripts/deployment/backup/b2_pc/adapter.py) | `211dbea2b37f4adce3c8eebc0e6594e9f43f7f21a65a4aaa2851f1ad0bfa8804` |
| [Builder](../../scripts/deployment/backup/b2_evening_pc/prepare.py) | `f097b1ac4da86d1b872de97a1a193c483d0a49c9da4c18db835eaa5aa38a632b` |
| [Handoff implementation](../../scripts/deployment/backup/b2_evening_pc/evening_transfer.py) | `fee16beb37d41f748776dded916fb3f335498a2775b1040c3d1a7cbbe6ffe0cf` |
| [Transport](../../scripts/deployment/backup/b2_evening_pc/evening_transport.py) | `d89c7067087890efe095be11bbdfb6be74acb255c6009735277c1d8fed29a84e` |
| [Isolated exercise](../../scripts/deployment/backup/b2_evening_pc/exercise.py) | `ec39bc7fda5e02af197e62d8165df9493953edcffec7f3ac9cdbfa3afe7185d5` |
| [Tests](../../scripts/deployment/backup/b2_evening_pc/test_evening.py) | `0277c1be1607b22c4960025662c94b6f48e13e0905b4a5021f824f91079cae81` |
| [PC library](../../build/WI-20261212-ATS-042/b2-evening-pc.zip), 24,726 bytes | `92183dc82763f0338c22a05340fae4d34ab61b9d96b5d6454b8e4e452d2354b9` |
| [Disabled preview](../../build/WI-20261212-ATS-042/preview.json), 6,616 bytes | `684403920e07ceb1adcccd5f70c6ad56992510784dac655510803c903bf20b2b` |
| [Full test log](../../build/WI-20261212-ATS-042/full.log) | `3c362e2f3d8967ae289392f67e7200c0c86b197948ddb8202cfcfecf9c2acc38` |

The [integration contract](../../scripts/deployment/backup/b2_evening_pc/README.md) covers protected dependencies and activation limits. The builder verifies the original adapter and imported local dependencies, then changes only the policy prefix, store, hour and HMAC binding domain in a private copy. The preview uses a placeholder ACL, eight exact routes, two disabled pythonw.exe tasks and no command shell. The library requires the reviewed checkout.

## Commands and tests

```powershell
$lab = 'scripts/deployment/backup/b2_evening_pc'
python -I -S -B "$lab/prepare.py" --first 2026-12-29 --check
python -I -S -B -m unittest discover -s $lab -p test_evening.py -v
```

The initial build omitted `--check` and used the fresh build/WI-20261212-ATS-042 directory. A subsequent check rebuilt both outputs in memory and matched their exact bytes. All temporary work ran inside WI042 and was removed. No earlier ZIP changed.

- [First run](../../build/WI-20261212-ATS-042/first.log) passed 1/5. Corrections targeted the synthetic HTTP context manager, the distinction between nginx method and IP denial lines, and Windows audit events that supplied only a quoted command line. A minimal signer and receiver check then passed.
- [Second run](../../build/WI-20261212-ATS-042/repaired.log) passed 4/5. The PC correctly rejected a fixture signed with WI038's default key. A focused probe returned AUTHENTICATION_FAILED. The isolated fixture now supplies the evening test key explicitly. The [seven-day case](../../build/WI-20261212-ATS-042/seven.log) then passed in 11.280 seconds.
- Final focused Python unittest suite passed **15/15** in 21.335 seconds, no skips, overlapping prior cases. The PC ZIP was unchanged throughout. Separate Python processes loaded pinned signer and worker archives. They used local Git OpenSSL SHA-256 `21c43808ddc48b9b2133ed4fe9f4f90d77305568ef3bb8291dd05d271e29a54b` with temporary synthetic Ed25519 material. Linux custody checks and clocks were simulated. No key material was retained.
- December 29, 2026 through January 4, 2027 were synthetic dates. Signatures were issued at 22:51 KST, delivered as 14 files across seven dates and checked against independently supplied synthetic ledger bytes at 23:00 and 23:30. The worker's actual _payload projected synthetic state. The monitor stayed quiet until 23:35, accepted and compared seven exact HMAC packets and reached terminality only on day seven.
- Negative cases covered missing dates, repeated or uncertain submissions, partial writes, mismatched policy, signature, ledger rollback, changed history, age beyond 2,400 seconds, elapsed windows, wrong probe, denied current billing month, redirects, oversize data, conflicting bytes, signed failure and late recovery across midnight. Uncertain claims stayed consumed after a successful read-only comparison.

## Risks and rollback

The suite used isolated callback doubles for channels and HTTP, a temporary public-key verifier, local files and in-memory SQLite. It does not prove protected guest isolation, independent ledger freshness, actual transport or TLS, native task behavior, storage durability, alert delivery, backup creation or restore. Preserve partial records, withhold the PC library and preview on any mismatch and reconcile separately. No service rollback is required. Independent review and any operational switch remain separate.
