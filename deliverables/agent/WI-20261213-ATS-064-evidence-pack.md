# Evidence Pack · WI-20261213-ATS-064

[Handoff](WI-20261213-ATS-064-handoff.md) · [REQ006](../user/REQ-20261213-ATS-006.md) · [Korean summary](../user/WI-20261213-ATS-064-summary.md)

## Summary and scope

Independent cr review, 2026-12-13 KST. Windows custody and offline admission tests passed. The operator must still prove continuity of the actual fence, the independent copy and the Linux service integration.

- [x] Reconcile [WI061](WI-20261213-ATS-061-evidence-pack.md), [WI062](WI-20261213-ATS-062-evidence-pack.md) and [WI063](WI-20261213-ATS-063-evidence-pack.md) with the previous capture and replay contracts.
- [x] Rerun the final Windows witness tests, including the epoch 62 limit, and the isolated JVM and database trial. Check the compiled helper against the allowed source and class set.
- [x] Report boundaries and interrupt handling to MA. Only this report and its summary were written by cr. No production data or credentials, remote shell, live installation, provider request, Git write or original evidence change.

## Reference documents

Context injected according to .claude/config/context-injection-rules.json for cr. See the handoff for complete pointers.

| Tier | Documents | Use |
|---|---|---|
| 0 | docs/standards/core-principles.md, development-standards.md, documentation-standards.md and glossary.md | Scope, source integrity and reporting |
| 1 | docs/policies/security-policy.md, quality-gates.md and access-control-policy.md | Credential custody, roles, isolation and recovery |
| 2 | AGENTS.md, docs/index.md, ADR-20261212-001, REQ003–006, WI029/032/033/038, WI058–063, project test and create-wi-evidence-pack skills | Trial and recovery contract, operator limits and evidence |

## Reproduction and results

The reviewed working tree was on main at 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81. The candidate files were outside that commit. Run from the repository root on Windows using the isolated Python harnesses in place of Gradle discovery for these standalone programs. The review captured sanitized console outcomes only. Both processes exited 0.

| Command | Review result |
|---|---|
| `python -I -S -B scripts/deployment/b2_history/test_witness_windows.py` | 3 passed in 81.189 seconds. Fresh temporary Windows DPAPI storage, user ACL, exclusive locking, protected reference, restart in a second process, refusal to sign while OPEN, recovery after a fresh fence, stale proof and damaged state refusal, HKDF separation and rejection of epoch 63. The object adapter ran in memory. |
| `python -I -S -B scripts/deployment/b2_initial_db/operator/test_entry.py` | PASS CLEANUP in 37.88 seconds. Disposable loopback MySQL instances and the actual WI044 JAR with synthetic policy text. Fourteen expected refusals included duplicated UUIDs, metadata failures, wrong platform, shifted inputs, wrong database identity, lost fence and an inconsistent replay frame. Enrolled 30 pending members, captured 52 tables, replayed one later synthetic revocation and retained 29 pending members. Repeating replay erased zero. |

Checked SHA-256 using Get-FileHash and an isolated Python read of [build_helper.py](../../scripts/deployment/b2_initial_db/operator/build_helper.py) source pins, the actual ZIP set, integrity and [entry.py](../../scripts/deployment/b2_initial_db/operator/entry.py) constants. WI044 JAR and runtime hashes matched. All five Java sources matched. The 39,601-byte helper contained exactly nine allowed classes with SHA-256 `421bc509c386ac136a1072d6915d73548c8569c371a1ec4edff52c8653ed24f2`. WI062 witness, ACL, generator and derivation hashes matched the WI062 report.

| Reviewed input | SHA-256 |
|---|---|
| [Windows session](../../scripts/deployment/b2_history/witness_windows.py) | 3b5e0b65b02b0f49fb6207b99bb2eaa1bdd9937b3a742013e9894294c8a21bb0 |
| [Windows test](../../scripts/deployment/b2_history/test_witness_windows.py) | a737bc587e5344cd6b010afb5d55efbe36473f964f4d23ebd5e9457323de35e5 |
| [Owner entry](../../scripts/deployment/b2_initial_db/operator/entry.py) | 5ea5590310a498ca48d4983f5f7d76bc9f76065b91a4a98ba105c5a45c727f6e |
| [JVM test](../../scripts/deployment/b2_initial_db/operator/test_entry.py) | 309b41efa57c9015cba5163416310c2b2f3640d0180a302b4c38c496041fa01c |
| [Point](../../scripts/deployment/b2_initial_db/point.py) | 22e06b2a863b8f6ed4bc88f8f7a7c42189f5ed10d50819da59e19ac2b31aa61b |

## Operator observations and remaining conditions

MA reported the VPS isolated restic round trip at 12:19 KST described in WI061 and the 12:22 KST isolated Linux synthetic database checks. A fresh source matched the server MySQL settings, including global UTC offset and system KST. The portable data and counters matched. A separate transient instance with a different UUID ran Point.restore_once on that Linux source and checked 52 tables, 2,972 rows and 30 members. The second check used a synthetic verification callback. It did not exercise the Linux WI063 child or enroll real users. MA confirmed unchanged B1 app and DB identities. The reviewer did not connect to the VPS.

1. Establish protected [Windows custody](../../scripts/deployment/b2_history/WINDOWS.md). Hold the exclusive session through each protected decision. Keep the latest encrypted reference outside the strictly enumerated key directory and independently verify it. Before any WI058 object PUT, durably save the complete encrypted receipt index and its trusted digest off the VPS. A digest alone cannot reconstruct object names and proofs. Store neither member rows nor raw credentials on the PC.
2. Preserve the existing 15 points. Verify the actual source, grant evidence, genuine stopped-writer fence and no automatic restart throughout the transition. Use distinct MySQL endpoints and private media copies. Confirm the reviewed runtime and policy pins, the Linux paths, ownership and capability constraints. The WI063 caller requires isolated no-site Python. The WI058/059 network adapters require available, trusted boto3 modules. Keep these roles separate. A passing Windows exchange does not exercise Linux-only run_once checks.
3. Independently verify the exact current ledger, encrypted chain and replayed state under the fence. Use a fresh signed challenge. Record OPEN and confirm its independent protected reference before exposing any writes. A previously signed snapshot or directory listing cannot establish the current epoch. The key derivation covers the retention horizon. Retain coverage until every affected backup and outstanding hold has been resolved. The 30-day point review is not the end of ledger coverage.

## Risks and rollback

The app can acknowledge a local withdrawal in OPEN before it has been independently witnessed. Loss of the original host in that interval, an unverifiable current reference or a simultaneous rollback of the whole PC requires a recovery hold. Keep all consumed claims and both generations on partial outcomes. Never reset the trust root, resubmit an unknown PUT, repeat enrollment or restart an old membership writer after sealing. Require reconciliation and a separately verified recovery before release. The reviewed tools do not automatically start a daemon, schedule a backup or grant service access.
