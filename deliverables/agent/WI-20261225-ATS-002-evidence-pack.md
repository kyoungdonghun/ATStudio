# Evidence Pack · WI-20261225-ATS-002

## Scope and outcome

2026-12-25 KST · MA · The December 23 restore on the existing VPS reached `QUARANTINE_ONLY` in 278 seconds. It recovered the files and parsed SQL without importing the database or starting a restored application. Separate-host recovery, production reopening and sustained independent monitoring remain open.

2026-12-25 KST · re · Windows local validation of the December 23 receiver and monitoring path for ⑯. 51 distinct local tests passed after corrections. The combined synthetic restore reached `QUARANTINE_ONLY`. No actual member records, operator credentials, delivery, provider access, schedule edits, retention actions or service changes were used in these local checks.

## References

[WI handoff](WI-20261225-ATS-002-handoff.md) · re · .claude/config/context-injection-rules.json. MA supplied Tier 0 context from docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md and Tier 1 boundaries from docs/policies/{security-policy,quality-gates}.md. Tier 2 pointers include [REQ](../user/REQ-20261225-ATS-001.md), [roadmap](../user/WI-20261223-ATS-069-summary.md), [operations entry](../../docs/current-operations.md#backup-and-recovery), and [receiver](../../scripts/deployment/b2_evening_live/server_recovery.py).

## MA field evidence · December 25, approximately 11:41–11:46 KST

The MA reported these observations from the existing Ubuntu VPS with systemd 255 and the independent Windows PC. This resolves the December 23 outcome still pending in [WI023](WI-20261223-ATS-023-evidence-pack.md). Historical failures and missing dates are unchanged.

1. PC authentication covered the December 13 initial DPAPI digest and pending record and the December 23 VERIFIED result. The base anchor, point, ticket, head and MAC agreed with the host. Commissioned files and units matched. The installed extended worker SHA-256 was eb5139bf5577f018758555e13044cb646445362ec0bf4932966ffeeb34f4696f. Local re reproduction using `continue_server.worker_bytes` on the pinned original independently produced the same digest.
2. MA passed the local server_recovery.py receiver identified below over stdin. The temporary root systemd group allowed only internal traffic, with a 1 GiB memory limit and 90% CPU quota. System paths were read-only apart from a unique 0700 work area. MA held the common operations lock and applied listing and resource checks, w.check_base, two storelib.native contexts, then server_recovery.quarantine.
3. The initial archive measured 10,407,950,725 encrypted bytes and 10,406,832,779 plaintext bytes. The December 23 point measured 1,659,591 stored bytes. The recovered manifest contained 423 media entries including the ownership marker. Media totaled 10,274,899,366 bytes. MA reported three delta entries. The assembled output comprised 425 entries including SQL and exclusions.
4. SQL parsing identified 52 tables, 3,007 rows and 211 tracks. Track 221 was absent. The ledger matched current bytes before and after, and verify_dump_erasure passed. All 422 current database file references collected by stable() appeared in the manifest. This comparison uses current references. No restored MySQL instance was queried.
5. Status was 0. The storage listing remained unchanged. MA confirmed work area cleanup, 64.59 GiB disk available, zero held operations locks, the same active application, database and nginx process IDs, and no next timer occurrence. No reservation was changed. The measured time covers quarantine, excluding database import, launch and service recovery.

## Local evidence and reproduction

`git status --short --branch` and `git rev-parse HEAD` showed main 7ab758e3d361ba9380b05c51128b60ada5eca813 with unrelated changes. The only local code addition by re is [test_recovery.py](../../scripts/deployment/b2_evening_live/test_recovery.py). `Get-FileHash` returned SHA-256 f31a53cce8ed0620b2df61f30124630de575212a83e4f3a6885e7b6602ed5d19 for the receiver and eb98c24c2a219a2ec557ff2027888087f217c2b9e9e0de2925c0237f14815ef2 for the original worker.

Run from scripts/deployment/b2_evening_live with the pinned Windows restic 0.19.1, synthetic WI060 files, WI046 release and DDL inputs listed in ../b2_initial/synthetic_058.py. The tests use local temporary folders and simulated storage.

| Command | Observed scope |
| --- | --- |
| `python -B -m unittest -v server_test test_continue_server` | 21 passed. Archive integrity, ticket and receipt checks, simulated systemd install checks, extension and rollback. |
| `python -I -S -B test_recovery.py -v` | 1 passed. Actual Windows restic and in-memory storage. Read both archives with separate scratch roots, reject root reuse and a wrong base anchor, reconstruct 52 synthetic table definitions, keep omitted media absent, preserve inputs, verify no object writes during recovery and reject a stale exclusion ledger. |
| `python -B -m unittest -v pc_test test_continue_pc` | 8 continuation tests passed. The original PC fixture setup stopped on MODE because isolated interpreter flags were missing. |
| `python -I -S -B pc_test.py -v` | 13 passed. Temporary enrollment, local signer interoperability, receipt tampering, missing results, lost acknowledgments and simulated alerts. |
| `python -I -S -B ../b2_history/test_history.py` | 8 passed from the b2_history directory using the pinned WI044 test JAR. Synthetic pilot, withdrawal, closure, independent witness, stale and replay rejection, retention, object identity, ambiguous writes and continuity. |

The first combined recovery test reached the stale-ledger assertion and errored on an incorrect exception namespace in the test. Correcting it to backup.protocol.GateError made the focused test pass. The final isolated run also used a matching three-column synthetic control definition. Other table definitions are minimal token fixtures. No SQL was executed.

## Operational interpretation

- The original worker admits December 13–19. continue_server.py adds December 23 to the installed worker. The new test supplies the corresponding calendar in memory. The PC extension uses the same extra date. A live operator must compare installed material and the independently authenticated receipt, ticket, date, base and object identity.
- The Linux adapter requires root-owned, trusted paths, two distinct new private workspaces, a held operation lock, bounded space and time, and the installed isolated Python package loader. The Windows tests do not establish those Linux conditions.
- The receiver checks content, the initial ledger prefix, daily ledger chain, history length and SQL token structure. It does not establish current independent exclusion coverage. scripts/deployment/backup/b2_native/b2_observe.py verify_dump_erasure checks the control head, pending cleanup, mutations and excluded member fingerprints against an authoritative ledger. Ledger comparison and snapshot inspection are bounded checks. Do not start an app or expose the raw quarantine.
- A separate recovery trial needs an independent current fenced checkpoint via scripts/deployment/b2_history/history.py Mirror.recover, replay of all later exclusions, and isolated verification of rows, media and removals including track 221 and its two former files. scripts/deployment/b2_initial_db/point.py restore_once accepts an initial admission package with bindings and counters. Its input format differs from the daily mysqldump. scripts/deployment/backup/online_restore.py binds a different capture protocol and uses the default MySQL socket. A daily import needs a compatible isolated adapter, an empty separate instance with its own socket, blocked outbound activity and background work, and fresh SQL and media reconciliation before any app validation.
- The PC date window and synthetic alerts do not establish seven days of independent coverage, delivery, acknowledgement or human response. The PC sender still references SENS in pc_monitor.py. No future dates were added.

## Risks and rollback

Only this pack and the new local test belong to the re changes. Revert those paths alone if needed. Temporary synthetic inputs were scoped to test-owned directories. Keep historical failures and claims. WI006 consolidates A–D and owns the user summary.
