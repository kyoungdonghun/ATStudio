# Evidence Pack · WI-20261213-ATS-061

[Handoff](WI-20261213-ATS-061-handoff.md) · [REQ006](../user/REQ-20261213-ATS-006.md) · [Korean summary](../user/WI-20261213-ATS-061-summary.md)

## Summary and scope

Independent cr review on 2026-12-13 KST. The synthetic initial point, ordered erasure history and clean database recovery pass their component tests. **Keep B1 active.** No operational backup or B2 admission was performed in this review.

- [x] Compare [WI058](WI-20261213-ATS-058-evidence-pack.md), [WI059](WI-20261213-ATS-059-evidence-pack.md) and [WI060](WI-20261213-ATS-060-evidence-pack.md) against [WI054](WI-20261213-ATS-054-evidence-pack.md) and MA observations.
- [x] Repeat positive and refusal paths with synthetic data, local restic, disposable loopback MySQL and a memory-only object adapter. Preserve existing fixtures and credentials. No remote access by cr.
- [x] Report custody, availability and integration limits to MA, retain sanitized local logs and update REQ006. This review owns only this report, its summary, the progress addendum and ignored WI061 test files. No application, release, earlier evidence or Git mutation.

## Reference documents

The cr handoff applies the Tier 0–2 injection rules in .claude/config/context-injection-rules.json.

| Tier | Injected references | Purpose |
|---|---|---|
| 0 | Core principles, development standards, documentation standards, glossary | Work and evidence requirements |
| 1 | Security policy, quality gates, access control policy | Custody and effects |
| 2 | AGENTS.md, docs/index.md, React best practices, ADR-20261212-001, REQ003–006, WI029/032/033/038/054/058–060 and backup sources | Scope, protected predecessor and recovery assumptions |

## Evidence pointers

Windows, main 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81, concurrent untracked changes. Python 3.14.3 and JDK 17.0.12. Recomputed WI044 JAR SHA-256 39825b9c50787f6874ab4a4e826f9c499e97d6f290b194d1cb2d133d036bb876 and WI046 release.zip 648bf06c3772ddadad7354595b8591d28dfee39c847bacebe43cd33dca0b70a0. The five WI058 pins and three WI059 production pins match their evidence. WI060 Admission.java SHA-256 b5da4885ff55a18490e21adde56ba1d7b7efc1f8100071f7b3c55003aece5e66 and point.py 22e06b2a863b8f6ed4bc88f8f7a7c42189f5ed10d50819da59e19ac2b31aa61b.

| Review target | Required condition |
|---|---|
| [Catalog](../../scripts/deployment/b2_initial/payload_058.py) 177 onward, [local](../../scripts/deployment/b2_initial/local_058.py) 178 onward | Bind the approved media inventory, new continuity marker, six DDL files, initial ledger, DB proof and exact release independently before packing. A syntactically valid marker alone does not establish the correct runtime binding. |
| [Store](../../scripts/deployment/b2_initial/store_058.py) 156–211 and readback | Pristine 15-point predecessor, separate namespace, single publisher, off-host pending receipt before first PUT, snapshot last, full readback. During publish the exact listing is checked. A separate recovery without expected_rows checks predecessor snapshot presence, so independently verify the complete B1 listing when asserting B1 preservation. |
| [History](../../scripts/deployment/b2_history/history.py) 114–192 and 233–274 | Retain the exact protected pending event and checkpoint. A fresh challenge brackets the full remote comparison on both sides. Require the correct independent epoch and an uninterrupted lock. OPEN, stale history, missing confirmation or source loss while OPEN withhold recovery. |
| [DB point](../../scripts/deployment/b2_initial_db/point.py) 51, 211–end and [Admission](../../scripts/deployment/b2_initial_db/Admission.java) | Trusted fresh tuple and DB digest, target identity and settings, empty DB, exclusive recovery claim, persisted counters and exact canonical re-export before replay. A CLOSE event prevents service recovery. The caller owns the independent grants, roster, actual policy and fence. |

## Commands and results

From the repository root run each path with `python -I -B -S` using the synthetic inputs documented in the linked evidence. Logs are in build/WI-20261213-ATS-061.

| Script | Log | Independent result |
|---|---|---|
| scripts/deployment/b2_initial/test_058.py | 058.log | 5 passed in 15.654 s. 176 entries, 79,960,995 bytes, 10 encrypted objects totaling 79,969,719 bytes. Denied drift, invalid route or prior, bad ACL, excess size, corruption, ambiguous PUT retry. |
| scripts/deployment/b2_history/test_history.py | 059.log | 8 passed in 121.212 s. WI044 pilot, withdrawal, CLOSE, old state, expired coverage, authentication drift, timeout readback and no replay. |
| scripts/deployment/b2_initial_db/test_archive_readback.py | 060a.log | Existing WI058 synthetic restored archive matched WI060 capture. New DB restored 52 tables, 2,972 rows, 44 counters, 8 non-identity entries, 30 pending and zero repeat erasures. Cleanup passed. |
| scripts/deployment/b2_initial_db/test_initial.py | 060b.log | 112.17 s. 43 → 43 → 52 tables. 2,941 existing rows plus 31, 2,563,242 SQL bytes. Independent clean recoveries retained 30 pending before and 29 after one withdrawal. Wrong digest, absent or stale authority, lost authority before claim and nonempty DB refused. Cleanup passed. |
| build/WI-20261213-ATS-061/join.py | join.log | One memory bucket retained the original 639 simulated objects and one encrypted WI059 pilot event during the WI058 ten-object publication. A separate session read the retained pending receipt and restored the exact point. WI060 restored 30 pending with 4 independently authenticated latest callbacks. After OPEN, reads using the old and current epochs failed with HISTORY_STALE_EPOCH and HISTORY_OPEN_OR_UNKNOWN. Cleanup passed. |

The ignored join probe SHA-256 is 87b8df2ee4dbd70c950a50e1f343080856be287451c4e8de7d08ac00528c4937. It combined the WI058 fake bucket with the WI059 content-addressed adapter, an ephemeral JDK Ed25519 witness and disposable AES key. It kept the canonical pending receipt in a second in-memory variable and passed the fresh readback into the WI060 archive test. Each latest callback used public Mirror.recover with an IndependentJournal epoch and checked equality against the original synthetic capture. This exercises integration on one PC. It does not establish durable independent custody, actual object service semantics or real control of writers.

## Remote observations supplied by MA

On 2026-12-13 at 12:10–12:18 KST the MA observed all 15 predecessor IDs, 639 objects and 10,334,516,835 bytes. Both new prefixes were empty. WI058 Store.pristine passed. Config and data samples had owner-only ACLs and anonymous HEAD returned 403. Their scope is two samples. The 423 public files totaling 10,332,046,007 bytes matched the previous verified manifest by SHA-256. The private continuity file matched separately. A read-only B1 projection found 43 tables, 2,941 rows and 210 active tracks. WI057 framed 2,737,448 bytes in memory. Recheck under a continuous fence before mutation.

At 12:19 KST MA ran WI058 Local.pack and Local.unpack with verified restic 0.19.1, a new temporary password and separate local repositories on the VPS. Only 176 synthetic entries, including the reviewed 153 release files, were used. All catalog fields matched for 79,960,995 bytes and 10 encrypted objects totaling 79,970,747 bytes. MA confirmed unchanged B1 app and DB process identities and scratch removal. This did not exercise a provider PUT, full-size media capture, live migration or service change.

## Risks, rollback and follow-up

1. Preserve the complete canonical pending.json plus independently trusted digest outside the VPS before the first archive write. The digest alone cannot recreate UUID, per-object index, expected sizes and manifest proofs. Keep the reference in protected approved custody separate from member data. Preserve the restic recovery path, policy domain and trusted current epoch. Verify recovery in a new session.
2. The 30-day date is a review point. There is no automatic deletion. Retain exclusion coverage through the last possible use of every affected copy and outstanding hold. MA supplied a separate monthly rate of KRW 20/GB. The 12,000,000,000-byte object ceiling equals KRW 240 per full month at decimal GB under that assumption, excluding history, additional charges, original usage, transfer and request pricing. This is a conditional calculation. No observed B2 production storage or invoice.
3. Keep overlapping backup writers and restarts excluded, recheck storage, deadline, disk and permissions, and require isolated B2 application readiness after real recovery. An initial point cannot reconstruct later accounts, consents, counters, payments, mail quotas or file changes. The evening worker cannot certify the latest withdrawal after loss during OPEN. Withhold recovery on uncertainty and preserve both generations and claims. Never clear or repeat a consumed enrollment or ambiguous upload, reinstate an old writer after sealing, or infer permission to delete.
4. WI062–064 own the protected Windows witness, operator entry and their review. The principal must still demonstrate real continuous fencing, complete archived point and history custody, isolated restoration, correct settings and post-switch observations. REQ006 remains open. This review authorizes no production change.
