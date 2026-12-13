# Evidence Pack for WI-20261213-ATS-059

[REQ006](../user/REQ-20261213-ATS-006.md) · [Handoff](WI-20261213-ATS-059-handoff.md) · [Korean summary](../user/WI-20261213-ATS-059-summary.md)

## Summary and scope

On December 13, 2026 KST, pg verified a bounded encrypted B2 event mirror and independent restore gate with the existing WI044 ledger class. **OPEN plus loss of the source remains unrecoverable.** No live access, credentials, deployment, timer, service change, Git mutation, cloud request or operational trial.

- [x] [history.py](../../scripts/deployment/b2_history/history.py) lines 56–71 reuse b2_observe's open ledger validator and add the WI044 final CLOSE rule. Lines 101–186 perform one-step publication, protected pending claims, GET-only reconciliation, two new challenges surrounding authenticated recovery, and optional surviving-source comparison. Lines 194–274 check fence, complete equality, continuity, independent current epoch, OPEN denial and exclusive new records.
- [x] [HistoryCrypto.java](../../scripts/deployment/b2_history/HistoryCrypto.java) uses JDK 17 AES-256-GCM, a 96-bit random nonce, 128-bit tag, padded event and domain plus position as associated data. New Ed25519 challenges bind the ordered object IDs, ledger digest, terminal head, repository, initial admission, witness key and retention deadline. Sign only off the source host.
- [x] [iwinv.py](../../scripts/deployment/b2_history/iwinv.py) constrains the configured endpoint, path-style bucket and b2-history-v1/ keys to the encrypted content digest. The fake S3 client exercised the object adapter. No connection or SDK construction tested. The MA reported no conditional PUT in the current client and no active versioning or Object Lock. Require a single fenced publisher. Content addressing and absence checks do not guarantee provider immutability against a privileged writer.
- [x] [Operating contract](../../scripts/deployment/b2_history/README.md) covers the required independent custody, release sequence, and limits. WI060 may consume only the recovered exact bytes and head with the admission verified independently.

## Reproduction and results

Windows main 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 with prior and concurrent changes. Python 3.14.3 and JDK 17.0.12. Ran `python -I -S -B scripts/deployment/b2_history/test_history.py` from repository root. [Fixture.java](../../scripts/deployment/b2_history/Fixture.java) uses only two compiled B2TrialExclusions classes from build/WI-20261213-ATS-044/reg/libs/ATStudio-0.0.1-SNAPSHOT-b2-test.jar, unchanged SHA-256 39825b9c50787f6874ab4a4e826f9c499e97d6f290b194d1cb2d133d036bb876. [test_history.py](../../scripts/deployment/b2_history/test_history.py) compiles into a disposable directory and uses temporary keys and a memory-only object service. No persistent test processes.

| Ignored output in build/WI-20261213-ATS-059 | Result |
|---|---|
| initial.log | Original seven tests passed in 79.620 seconds |
| witness.log | Eight passed in 120.286 seconds, zero skipped, after adding the independent on-disk epoch and isolating signing from the fixture |

Covered all three WI044 events byte-for-byte, old local vs newer independent history, older mirror vs newer live source, changed key, absent head, malformed chain, replayed signature and reordered, missing, shortened or altered objects. Checked OPEN, ENABLED, unknown, losing the fence during a restore, independent restart, stale epoch and stale finalization. Refused missing or expired coverage, history past 4,096 entries, credential denial, and writes after a consumed claim. Simulated missing and committed writes after timeout. Only positive exact readback reconciled. Unrelated synthetic root and initial configuration remained intact.

Final source SHA-256 for history.py is 8a5a2048422fa434a950025ddb59a9ffd7f626f97d0b522df28f8531a2c998e5, HistoryCrypto.java a822dd6ea7384c1fb4d11ffdff6d3e91e2517eb04d1880985da5d08e62b0f4c6 and iwinv.py 4865d3005193bdb9033874c9c613bac242465c36d977509261a077fb411a62dd. Changes limited to the six files in scripts/deployment/b2_history, this report pair and ignored logs. Existing handoff and earlier evidence preserved.

## Bounds, risks and rollback

The 172-byte event bodies cost 5,504 bytes for a seal, 30 withdrawals and CLOSE. At 4,096 events the body ceiling is 704,512 bytes. A clean sequence of N publications needs N PUTs and 3N−1 GETs. Each complete remote comparison adds N GETs. These are calculations excluding metadata, billing minima, transport, failed attempts and unrelated usage. This bound applies to this tool only. App withdrawal continues locally if the mirror has reached its ceiling. Preserve that ledger and withhold restore.

Retain keys and the full exclusion chain through the last possible use of any affected copy and resolution of outstanding holds. Time checks do not establish actual provider retention, expiration or completeness. Never count a self-signed old state, the local DB, old B1 points or a prior nightly witness as current. Preserve pending claims and both systems on ambiguous outcomes. Do not issue another PUT or reopen an old writer. The independent monotonic epoch, signing service custody, effective continuous fence, provider permissions, recovery of key material and trusted state replication are operational inputs still unverified. The tested laptop is one failure domain. The service does not synchronously seal each event. Withhold this library and leave B1 unchanged until all operational prerequisites are met. WI061 owns independent review.

## References

Injected through .claude/config/context-injection-rules.json for pg, required tiers 0 and 1. Tier 0 core-principles, development-standards, documentation-standards, glossary. Tier 1 security-policy, quality-gates and access-control-policy. Tier 2 AGENTS.md, docs/index.md, React guidance, ADR-20261212-001, REQ003–006, WI029/032/033/038, [WI053](WI-20261213-ATS-053-evidence-pack.md), [WI054](WI-20261213-ATS-054-evidence-pack.md), B2TrialExclusions, b2_native and b2_link.
