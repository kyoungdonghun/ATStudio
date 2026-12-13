# Evidence Pack — WI-20261212-ATS-048

2026-12-13 KST · qa-integ · Windows Python 3.14.3 · main `0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81` with shared local changes. [REQ010](../user/REQ-20261212-ATS-010.md) · [Handoff](WI-20261212-ATS-048-handoff.md) · [Korean summary](../user/WI-20261212-ATS-048-summary.md)

## Summary and DoD

- [x] WI045's one-shot synthetic entry emitted the exact 14-plus-one baseline and four pins accepted by WI047 revision 03. A second entry failed and the simulated backend recorded one capture.
- [x] WI047's signer produced seven detached Ed25519 signatures. WI046 delivered all seven pairs. The worker verified the signatures 28 times during the success run and emitted seven original HMAC receipts. WI046 accepted and compared all seven originals through in-memory HTTPS across daily SQLite reopenings.
- [x] Retained negative and failed runs. No existing package, deployment, operational data, system trust, external network, service, real mail, charge or Git write. No real capture or restore.

## Reference documents

Handoff context under .claude/config/context-injection-rules.json for qa-integ, isolated cross-stage verification.

| Tier | Inputs and purpose |
| --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md for scope, conventions and reporting |
| 1 | docs/policies/{security-policy,quality-gates}.md for synthetic inputs and quality checks |
| 2 | docs/index.md, REQ010, December 12 WI001, 020, 021, 024, 028–047, evidence-pack-standard, access-control-policy, eval-report-template for history and boundaries |
| 2 | scripts/deployment/backup/{b2_native,b2_rehearsal,successor,daily_native,b1_final,b2_evening,b2_evening_pc}, WI036 and WI041–043 artifacts, [WI045](WI-20261212-ATS-045-evidence-pack.md), [WI046](WI-20261212-ATS-046-evidence-pack.md), [WI047](WI-20261212-ATS-047-evidence-pack.md) for the candidate pipeline. Frontend references were out of scope. |

## Evidence pointers

| Source or artifact | SHA-256 |
| --- | --- |
| [WI045 B1](../../build/WI-20261212-ATS-045/b1-final.zip) | `c27c4d2a90c55b4618f60484d16116e59db8569020cedbdc4fae6276e09d428d` |
| [WI046 PC](../../build/WI-20261212-ATS-046/b2-evening-pc.zip) | `2253473e9fbfc42e5c489957ab6950a1e3e8a4e3ccdd882779fed68c29f3e734` |
| [WI047/03 worker](../../build/WI-20261212-ATS-047/03/b2-daily.zip) | `a3348a68091192c1f84d7e80eac0800fb3b2a929b547fd9c72f563eaa9f4a87a` |
| [WI047/03 signer](../../build/WI-20261212-ATS-047/03/b2-witness.zip) | `8a2cb23d20d8a37ce92d0aabc6d86f9a7bfd55f5e49e00af89d2406efac3b1cb` |
| [WI047/03 preflight](../../build/WI-20261212-ATS-047/03/evening_host_check.py) | `cf9a5ddd9fd49136ba574e9fd984797e3101e2135974d19977fe5da2cb123459` |
| [Isolated stages](../../scripts/deployment/backup/b2_evening_integration/stages.py) | `60df192acebb14732584bb474dfa734852d8b26c514785dc5fd0705da3fae1c7` |
| [Memory HTTPS](../../scripts/deployment/backup/b2_evening_integration/memory_https.py) | `bda9908967ef8323e86af57bcb565685c0729f5b40d2201b11bcd6ed03f201ac` |
| [Acceptance tests](../../scripts/deployment/backup/b2_evening_integration/test_bridge.py) | `8175e073b94730c2276098601f1cf379d9b49bb9eff442adfb15948d6a5f295c` |
| [Reproduction](../../scripts/deployment/backup/b2_evening_integration/README.md) | `7567e506ef7b1db7be8f23afdd75962abf6b5d43d7a3f902bdf471c19a35c986` |
| [Final log](../../build/WI-20261212-ATS-048/05.log) | `8cecd8ee8e9025d92fe37b0288d7e21b00aae709dd69e39227ba6cc3b23ad68f` |

The stages module checks all four manifests, PC dependencies, selected fixture inputs and Git OpenSSL SHA-256 `21c43808ddc48b9b2133ed4fe9f4f90d77305568ef3bb8291dd05d271e29a54b`. It adapts the pinned historical test scaffolding in memory. The B1 stage uses the entry portion of test_final.py. The B2 stage reuses the WI036 and WI041 fixtures with WI039-style independent spool checks. All executable candidate modules are loaded from the reviewed ZIPs or their exact extracted bytes.

## Commands and tests

```powershell
python -I -S -B scripts/deployment/backup/b2_evening_integration/test_bridge.py
```

- On December 12, [preparation](../../build/WI-20261212-ATS-048/prelim.log) stopped on a B1 custody count error. The 22 ZIP entries include one manifest and 21 hashed files. The corrected [B1-only probe](../../build/WI-20261212-ATS-048/prelim-b1.log) succeeded. A [memory-only handshake](../../build/WI-20261212-ATS-048/prelim-tls.log) negotiated TLS 1.3. Revision 02 was superseded before any joint execution.
- On December 13, [attempt 01](../../build/WI-20261212-ATS-048/01.log) stopped before tests because a previous test fixture used a local variable named baseline. Renaming the injected B1 value removed the collision. [Attempt 02](../../build/WI-20261212-ATS-048/02.log) passed the focused seven-day case.
- [Attempt 03](../../build/WI-20261212-ATS-048/03.log) passed 6/7. The B1 and release-failure fixtures used the same fixed snapshot ID. [Focused probe 04](../../build/WI-20261212-ATS-048/04.log) required B2_REUSED_SNAPSHOT before release for that original ID. A distinct synthetic ID reached the unchanged pending-release assertion. Both cases produced a signed failure packet.
- [Attempt 05](../../build/WI-20261212-ATS-048/05.log) passed **8/8** in 39.409 s with zero skips. Earlier counts overlap. All pins and manifests passed the separate post-run check. No temporary directories remained.

The synthetic B1 date was December 13 at noon KST. The independent B2 fixture used December 13–19, issuing at 22:51 and entering the worker at 23:00:02. The worker received the exact serialized B1 baseline, checked all four pins, rejected altered B1 evidence, and compared the growing prior inventory through 22 distinct IDs. It ran its own verify_erasure and Ed25519 logic against a synthetic empty exclusion ledger and database response. Positive captures used simulated source states with real attachment, dispatch, publication and ledger code. The test read every receipt from the worker spool and checked its signed state against the released state. No packet factory supplied the success bytes.

The PC issued 14 GET requests in the seven-day restart test. It stayed quiet at 23:34:59 and confirmed each date from 23:35. The receiver used Python HTTP serialization and response parsing, ephemeral test TLS credentials and paired SSL memory BIOs. Untrusted certificates and wrong hostnames produced no HTTP request. Late missing receipts recovered hourly with the initial local alert retained. Wrong-day packets, invalid MACs and conflicting comparisons failed. A changed witness prevented publication and the PC observed a missing receipt. Reused snapshots and a pending release yielded BACKUP_FAILED. An ambiguous alert submission remained consumed.

## Risks and rollback

All stages shared one Windows host with temporary storage, mock clocks, authorization, DB, service identities and repository inputs. File callbacks simulate protected handoff. The signer and worker run in separate processes. This does not establish independent custody, live ledger freshness, DNS, proxy ACLs, deployed TLS, scheduler behavior, provider or cost controls, or restore readiness. Withhold the reviewed candidates on drift. Preserve original archives, failed logs and unresolved operational evidence. No service rollback is needed. WI048 blocks no further item.
