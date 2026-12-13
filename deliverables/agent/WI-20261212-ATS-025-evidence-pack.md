# Evidence Pack WI-20261212-ATS-025

## Summary

2026-12-12 KST · se · Windows Python 3.14 · main 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 with shared changes. Built the unarmed B2 native capsule and exercised synthetic dispatch, backup and signed publication.

## Scope and DoD

- [x] Separate reproducible distribution with immutable inputs and external authorization. No old pilot source or claim changes.
- [x] Seven-date local integration plus failure paths, isolated file and process fixtures, cleanup checks.
- [x] No remote operations, server access, cost, live credentials, installation, Git mutation or independent review.

## Reference documents

[Handoff](WI-20261212-ATS-025-handoff.md) and [REQ](../user/REQ-20261212-ATS-005.md). Injection follows .claude/config/context-injection-rules.json for se.

| Tier | Pointers |
|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md |
| 1 | docs/policies/{security-policy,quality-gates}.md |
| 2 | docs/index.md current entry, December 4 WI001 and December 12 WI001/011/012/014/016/020–024, scripts/deployment/backup, scripts/validation/synthetic-full-restore, scripts/deployment/b2_nginx.py, src/main/resources/schema.sql. [WI020](WI-20261212-ATS-020-evidence-pack.md) release, [WI021](WI-20261212-ATS-021-evidence-pack.md) calendar and [WI024](WI-20261212-ATS-024-evidence-pack.md) limitations. |

## Evidence pointers

[Source and external commissioning contract](../../scripts/deployment/backup/b2_native/README.md). The [local ZIP](../../build/WI-20261212-ATS-025/b2-daily.zip) contains 21 Python modules and custody.json. Archive SHA-256 `6aad3b67ddc18c174f1f90ef66b6bdb992c882d9ada24793a4726bd192c576af`. Custody SHA-256 `3747368adbfb609ab87a0152d181a9d803e162f816ccdaddbe8a3950e3f9f3ba`. Both local builds matched, all member hashes matched and ZIP CRC passed. Checkout hashes for b2_observe.py, b2_witness.py and b2_receipt.py match [WI026](WI-20261212-ATS-026-evidence-pack.md) and [WI027](WI-20261212-ATS-027-evidence-pack.md). The independent signer stays outside this distribution.

- package.py scope and package derive daily_scope.py from the LF-normalized daily_native/daily_job.py pin 9e2270424d5a77c2c5d43a4e5a9ad584fa3d89ff05c2a64d1c7ca6a137ef3616. The capsule carries its own B2 service, watcher, heartbeat, effective mode, signed witness checks and pre-SEAL parser. Alternate original CLIs exit before imports.
- b2_job.py bootstrap, material, commissioned, begin and execute enforce the external arm, source/units, storage and state tip, preflight opportunity, isolated proofs, dispatch_attached and export. b2_units.py renders three inert unit files. b2_checks.py binds fresh dated cost decisions and verifies actual frozen dump coverage, witness consistency and new snapshot identity.
- test_b2_job.py uses the extracted distribution in a fresh isolated child. The public test wrapper also compares deterministic bytes and verifies CLI refusal. The child inherits only synthetic test collaborators after package modules load.

## Commands and tests

```powershell
python -I -B scripts/deployment/backup/b2_native/package.py build/WI-20261212-ATS-025/b2-daily.zip
python -I -B -m unittest discover -s scripts/deployment/backup/b2_native -p 'test_b2_*.py' -v
```

[Final log](../../build/WI-20261212-ATS-025/tests.log) SHA-256 a06fa2d16a1e818ce52644ddfb8bca46660954273a9f03566a81f5b0f76a29a4. Python unittest is the relevant project runner. No application builds were needed.

| Suite | Passed | Failed | Skipped |
|---|---:|---:|---:|
| Capsule wrapper including nine child cases | 1 | 0 | 0 |
| Observation and independent signer | 9 | 0 | 0 |
| Receipt | 13 | 0 | 0 |
| Total in 16.990 s | 23 | 0 | 0 |

Seven consecutive dates exercise real policy creation, observation-to-proof assembly, attached dispatch, original ledgers and signed publication with a synthetic service backend. Separate child cases execute the packaged OnlineCapture with an in-memory repository, synthetic 52-table CLI responses and filesystem mailbox. Success observed FREEZE, SEAL and RELEASE. Unparseable frozen SQL observed FREEZE alone, HOLD and a signed failure. Negative cases also include 16 MiB and token overflow, reused snapshots, changed witness, spent preflight, missed/duplicate/expired dates, stale or absent authority, unit and evidence drift, broad egress and size limits. The worker child forbids sockets and subprocesses. The separate signer suite uses local OpenSSL. Cleanup assertions cover child temporary roots and extracted archive.

Earlier development checks exposed overlapping AST replacements and isolated import failures in secondary entry points. Guard insertion now precedes imports. The fixture initially expected the wrong missing-arm exception and used an unavailable Linux shared lock path on Windows. That open failed before creation. Synthetic lock access now uses the temporary directory. A Windows bridge string also failed POSIX unit validation and was replaced by the canonical synthetic Linux descriptor, with the in-process mailbox passed explicitly. Earlier combined results are in tests-first.log. The final run supersedes them.

## Risks and rollback

No native Linux process, effective systemd configuration, cgroup limits, actual DB or provider operations, current pricing, real witness delivery, nginx, Windows observer, notifications, restore or production activation were tested. Keep this ignored candidate withheld. Reconcile any future failed or ambiguous trial with immutable records retained. No automatic cleanup, re-arm, retry or rollback of prior history. The logical byte limits do not enforce a provider billing cap. Independent review remains separate under Extra High before any commissioning decision.
