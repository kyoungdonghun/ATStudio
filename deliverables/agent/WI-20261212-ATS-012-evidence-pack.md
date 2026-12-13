# Evidence Pack for WI-20261212-ATS-012

SE, 2026-12-12 KST, local Windows checkout of main at 0d2299e with concurrent WI011/013/017 changes. [REQ](../user/REQ-20261212-ATS-002.md) · [Handoff](WI-20261212-ATS-012-handoff.md) · [Summary](../user/WI-20261212-ATS-012-summary.md)

## Scope and outcome

- [x] Implement the withdrawal hook, gated trial closure and offline exclusion replay for explicitly enrolled users. Reuse the existing password validation and TEST billing cleanup interfaces.
- [x] Run a synthetic 52-table MySQL exercise with separate restored data, private file copies, a provider double and a fault-injected file deletion. Check protected user, catalog and paid records.
- [x] Exercise non-B2 behavior, rejection of damaged/old authority, rollback after durable intent, unsafe storage paths and raw attachment bounds.
- [ ] Cross-layer acceptance and independent review remain with WI014/015. No VPS, actual enrollment, customer data, production restore, external payment or email, vendor cleanup, exposure or release action.

## Reference documents

SE under `.claude/config/context-injection-rules.json`, security and data lifecycle scope.

| Tier | Pointers |
|---|---|
| 0 | docs/standards/core-principles.md, documentation-standards.md, development-standards.md and glossary.md |
| 1 | docs/policies/security-policy.md and quality-gates.md |
| 2 | docs/index.md, REQ-20261212-ATS-002, WI-20261212-ATS-004/006/007/008/010 records, handoffs 011/012, src/main/resources/schema.sql and scripts/database/manual-wi20261212-011-b2-trial.sql |

## Implementation pointers

The new service classes are under `src/main/java/com/atstudio/atstudio/service/`.

- `B2TrialWorkGate` uses a fair, single-node reader/writer barrier, DB admission and a marker-bound startup check. Scheduled work must acquire the read side before any write or provider handoff and recheck the applicable user/consent. WI017 owns those entry points. WI011 owns user access, signup, consent and DDL.
- `B2TrialErasureService` validates the credential snapshot supplied by WI011 against a newly locked user in an independent transaction. It records the exclusion first, revokes sessions and pending work, then erases dependents in FK order. A failed transaction after the durable append pauses the gate. The agreed signature is `withdraw(Long, String verifiedPasswordHash)` to avoid an outer transaction holding the user row. No user-supplied hash is accepted by an API. A pending cleanup returns a distinct trial error. The offline close compares an expected cohort count and digest under the singleton lock. Closure commits before processing members. No network handler or scheduler invokes closure or replay.
- `B2TrialExclusions` stores a hash chain over random per-enrollment UUID digests and a terminal close record in an independently supplied file, bounded at 32 MiB. The B2 marker requires `app.b2.trial-ledger` outside both media roots. Ordinary builds neither load the file nor authorize cleanup. The append fsync precedes DB commit. The B2 startup compares the ledger and DB head and checks all enrolled keys in pages of 256. It refuses outstanding owners or file cleanup. No ledger scan is done in the usual per-request gate. Startup, new enrollment, exclusion and restore perform full reads. Missing, corrupt, divergent, rolled-back or closed state prevents reopening. The ledger is a private restore safeguard and its digests remain sensitive pseudonymous records.
- `B2TrialRecords` uses only explicit SIGNUP/PILOT ownership. It rejects nonmember, admin and catalog-owner targets. It removes verification/reset tokens, social logins, consent/marketing and price choices, pending notices, playlists and likes, downloads, licenses, inquiries and replies, certification records, matching completed private company mutation paths, channel items, scoped audit records and settled payment/entitlement dependents. Mixed export batches retain the other owners. A detached snapshot matching only a mailbox requires review. Unknown FKs and unresolved company storage work prevent a successful purge. No generic cascade or business-data truncation.
- A normal active TEST agreement is cancelled locally. The existing withdrawal cleanup service may process a known eligible key on the initial withdrawal or close. Its transaction is suspended from the caller, and only the resulting DB state can establish completion. In-progress orders, unresolved provider responses, pending keys, reconciliation work and settlement imports are held. In these cases user-facing identity fields are replaced or cleared and the minimum payment graph still required by the current FKs remains inaccessible to the withdrawing owner. The hold is an incomplete operation requiring review, not a new retention entitlement. No provider action is initiated by restore replay.
- `B2TrialFiles` validates generated playlist thumbnails, inquiry attachments and matching company document namespaces. Reference removal and queue insertion commit together. Files are removed using the existing storage and continuity checks only after commit. Raw file rows are bounded at 4096 per owner before removal. Public and private shared references are checked again. Owner processing is separate from the paged retry queue. Deferred files stay queued.

## Commands and results

From the checkout root on this Windows host, using JDK 17 and disposable MySQL 8.0. The first command generates the isolated Gradle init file used in the second command.

```powershell
python -I -B scripts/validation/synthetic-full-restore/rehearse_b2_erasure.py
$base='build/WI-20261212-ATS-012'
.\gradlew.bat --offline --project-cache-dir "$base/cache" -I "$base/erasure.gradle" -Pb2Test=true test --tests "*B2TrialErasureGuardTest" --max-workers=2
```

- `scripts/validation/synthetic-full-restore/rehearse_b2_erasure.py` accepts no arguments and reuses `windows_roundtrip.database` for a private instance bound to loopback. It checks the owned temporary datadir, creates randomly named source and restored schemas with a restricted test user, and dumps only the synthetic source. No existing database configuration is accepted. Final output in ignored `build/WI-20261212-ATS-012/rehearsal.log` was PASS for prepare, withdraw, restore, close and local fixture disposal.
- `src/test/java/com/atstudio/atstudio/service/B2TrialErasureMysqlFixture.java` checks one original pilot grant, an unverified registration, an unrelated user, a paid member and an admin. The independent snapshot predates withdrawal. Deferred deletion left one pending file after DB cleanup. Replay cleared it, repeated replay was safe, the original enrollment UUID could not be reused, and a new unverified account could use the original email and nickname. Active agreement cleanup used a test double at the withdrawal-cleanup boundary with one simulated success. A second ambiguous order remained held, replay did not repeat cleanup, and only a separately simulated resolution cleared it. The closure race held a reader, then checked closure and later delivery refusal. Restored catalog and shared bytes and relational links were checked directly.
- `B2TrialErasureGuardTest.java` passed 5/5, zero skipped or failed, per isolated `gradle/test-results/test` and `unit.log`. It includes DB rollback immediately after ledger append and 4097 repeated file rows. Early fixture generation failed on the required marketing policy version and an absent campaign update column. The generator was corrected against the actual DDL, including the required playlist order. No service guard or schema constraint was relaxed. Both the initial successful MySQL exercise and a further run with the final changes passed.

## Remaining limits and rollback

- The ledger is the independently maintained latest authority. A hash chain alone cannot detect joint rollback or substitution of **both** the authority and database. Protect this file outside backup roots and independently verify the latest head and its provenance before offline replay. Keep writes, account access and outbound tasks disabled throughout restore. Do not create a fresh empty authority to recover an existing instance. A pre-B2 43-table restore lacks enrollment provenance and the control row. Never fabricate replacement UUIDs or re-enroll its identities based on email or role. Recover the original approved mapping independently or keep those accounts offline.
- Single-process barrier only. Do not deploy a second writer without equivalent coordination. Database rollback or malformed/missing authority, ambiguous files and unresolved payment evidence require reconciliation. The source checkout provides a local harness only. No public endpoint, production close command or restore automation was installed. The fixture does not test provider network behavior, production traffic, external inboxes, already downloaded attachments or CSV files, vendor retention, pre-existing logs or backup media destruction. Resolve independent exception authority, access, minimum fields and expiration before deployment. Verify existing logs and nonrelational copies separately.
- The local harness removes only its own temporary instance and private synthetic workspace. No production rollback applies. If superseded, withhold this candidate and its corresponding WI011/WI017 bindings. Never roll back a retained exclusion head, re-enable an erased identity or use restore as an exception to the closure decision.
