# Evidence Pack · WI-20261213-ATS-080

[Approved scope](../user/REQ-20261213-ATS-007.md) · [Handoff](WI-20261213-ATS-080-handoff.md) · [Prior field evidence](WI-20261213-ATS-078-field-addendum.md) · [Korean summary](../user/WI-20261213-ATS-080-summary.md)

## Result and scope

On 2026-12-13 KST the SA verified a seven-date B2 capture worker, installer and recovery adapter on Windows with disposable synthetic data. The MA owns all VPS actions. [WI082](WI-20261213-ATS-082-handoff.md) owns independent review. This evidence establishes no scheduled capture or live restart.

- [x] A fixed December 13–19 schedule, 23:00 Asia/Seoul, no catch-up or automatic retry. The first installation requires December 13 before 22:00 KST.
- [x] Ed25519 daily authority and authenticated receipts compatible with [WI081](WI-20261213-ATS-081-evidence-pack.md) and [WI083](WI-20261213-ATS-083-evidence-pack.md). The daily signing key has no authority to reopen an application.
- [x] Hold on stale exclusions, changed media, missing references, unverified prior inventory, duplicate claims, uncertain earlier writes, storage drift, tampering or a broken archive.
- [x] Synthetic local encrypted archive round trip, read-only retrieval and offline merge of unchanged, removed, replaced and added files. No real DB import or reopen.

## Injected context

The SA used the handoff's tiered inputs per `.claude/config/context-injection-rules.json`. Tier 0 covers `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md`. Tier 1 covers security, quality and access policies. Tier 2 covers AGENTS, current decision entry, approved REQ007, the WI078 completion addendum, WI046 observer, WI058 local archive, WI059 erasure history, WI070–071 publication and WI081/083 wire contracts. Historic source and evidence remain separate.

## Implementation and constraints

- [server.py](../../scripts/deployment/b2_evening_live/server.py) renders the service and seven timer entries. A trusted Linux transport must pin the imported module set before running `main(root, execute=False)`. This runs a capture rehearsal including local decryption and unit validation with no provider write. Execution repeats those checks, requires WI083 enrollment, creates exclusive files, binds their digests, reloads systemd and enables only the timer. Existing paths block installation. The service bounds memory to 1 GiB, disallows swap and restricts networking and filesystem writes. Its wall clock bound is 1,750 seconds.
- [server_worker.py](../../scripts/deployment/b2_evening_live/server_worker.py) reads the deployed B2 MySQL instance with a read-only query transaction and a separate consistent single-transaction dump. It uses the existing private member client profile on the host. The capture relies on a 52-table InnoDB schema with no triggers, routines or events. SQL is limited to 16 MiB and processed in memory. The worker retains the existing operations lock, joins no freeze protocol and has no app restart command. Before/after DB inventories, storage mutation high-water marks, process IDs, file identities, content, ledger and actual dump erasure checks reject conflicting work. This is a guarded online capture, not a global SQL and filesystem transaction. Out-of-band writes are outside the application-writer assumption.
- The immutable WI070 base is reconstructed from the retained B1 final manifest, B2 marker and empty public staging directory. Its media digest must match the independent WI070 commitment. Prior B1 objects are checked by inventory, B2 by pinned layout, metadata readback and listing continuity. The worker does not download every unchanged base data pack nightly. Keep the original 15 B1 snapshots and WI070 initial one, base metadata, prior manifest, state, private storage credentials, route allowlist, recovery key and history.
- Each day has an isolated `b2-evening-v1/ats-b2e-20261213/YYYY-MM-DD/` prefix. It carries encrypted SQL, the complete ledger, a manifest, and only files differing from WI070. A file added since WI070 is included on each day it remains, so one day's recovery never depends on the intervening daily sets. The independent `b2-history-v1/` path grows only by authenticated fixed-size 172-byte events. The 12,000,000,000-byte cap bounds each committed day including a conservative history allowance. The signed daily byte count includes that day's ciphertext and verification object, excluding separate history storage. This is not a monetary cap. Each point records a review 30 days after capture. No delete or expiry operation is scheduled.
- Daily success requires one authorized 22:51–22:59 KST ticket, current matching ledger, an unused date, the full prior inventory chain, stable source, encrypted readback of every new object, local restore, final object publication and readback, successful scratch cleanup and final checks. A missing ticket leaves that day without a point. A durable claim lacking a completed chain blocks subsequent publication until reconciliation.
- [server_recovery.py](../../scripts/deployment/b2_evening_live/server_recovery.py) is an offline, read-only, quarantine-only adapter. Supply an independently authenticated WI070 receipt and WI081 daily result, two fresh isolated private workspaces and a new quarantine path. Verify each restored file and construct only the manifest's final tree. The raw SQL and files may contain personal information from before a later withdrawal. Obtain a current independent WI059 fenced witness and apply all later exclusions before any application recovery. Do not use a dated receipt, status hash or old B1 snapshot as reopen authorization.

## Test evidence

Run `python -I -S -B scripts/deployment/b2_evening_live/server_test.py -v` from the repository root on the designated Windows toolchain with the pinned restic, OpenSSL and JDK artifacts. The [test file](../../scripts/deployment/b2_evening_live/server_test.py) uses a synthetic object store and no remote endpoint.

- The MA's initial field rehearsal returned BASE_MEDIA because the reconstructed layout omitted an empty directory. An exact 429-entry synthetic commitment now tests both the positive case and rejection of the 428-entry alternative. The MA separately owns field verification.
- The first extended checkpoint test failed on an incorrect mock signature. The corrected focused test passed. Following WI082 review, raw SQL and ledger staging moved entirely to memory and success follows successful teardown. The previous test path fixture no longer fit that signature and was changed to use bytes for both. Early logs remain historical.
- Final run `build/WI-20261213-ATS-080/validated.log` passed 12 of 12 in 42.704 s. Coverage includes actual Java Ed25519 to OpenSSL, PC receipt classification, timed gates, Java AES-GCM two-event history extension and rollback rejection, storage loss and corruption, bounded child output, real pinned restic encryption and decryption, second read-only retrieval, offline merge and rejection of an altered base. The synthetic receiver used a smaller 12 MB staging envelope. No actual operational credentials, signed daily tickets, SSH, external writes or Git actions by this assignee.

| Candidate | SHA-256 |
|---|---|
| server.py | d6f2494f3c0ae1937dcaaca2bc5a00f7b589443c5eed46e97882a42178557943 |
| server_worker.py | eb98c24c2a219a2ec557ff2027888087f217c2b9e9e0de2925c0237f14815ef2 |
| server_recovery.py (offline) | f31a53cce8ed0620b2df61f30124630de575212a83e4f3a6885e7b6602ed5d19 |
| server_test.py (local) | d981403316ad1cd511298876ec7c6ec35d117113c30645d101d62c760323e8f0 |

## Risks and rollback

Verify the effective sandbox, route, SQL access, inventory and timer on the target separately. If a deployment is interrupted, inspect service/timer files and active status before attempting any change. Disable only the new timer to stop future attempts under operator authority. Retain the working record, claims, ciphertext, receipts, exclusion state and historical recovery points. For any uncertain write, compare private pending content and the original storage inventory read-only. Do not delete evidence, reset claims or retry a published date. Recheck the source services and lock after worker exit. A 23:35 PC confirmation is separate evidence after each actual scheduled invocation.
