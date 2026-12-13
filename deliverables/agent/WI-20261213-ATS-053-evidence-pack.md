# WI-20261213-ATS-053 | Recovery after initial admission and a later withdrawal

[REQ006](../user/REQ-20261213-ATS-006.md) · [Handoff](WI-20261213-ATS-053-handoff.md) · [Korean summary](../user/WI-20261213-ATS-053-summary.md)

## Summary and scope

SA, December 13, 2026 KST. On Windows, a clean restore of the admitted B2 database and offline replay of a later withdrawal matched the post-withdrawal data-only dump. A stale local database and a stale local ledger together pass local startup. The independent latest head rejected that pair. The finding is material to WI054.

- [x] [test_replay.py](../../scripts/deployment/b2_data_transition/test_replay.py) validates inputs and creates one loopback B1 instance, one shadow, and four fresh, sequential restore instances with different data directories and verified UUIDs. At most two instances run concurrently. It authenticates exact dump bytes against in-memory commitments retained by the parent harness, separately from each restored DB. It uses the original 43-table SQL and five approved migration scripts to recreate DDL. Only when importing backed-up rows into the fresh test schemas does the harness omit the final singleton seed. The original control row must come from the dump.
- [x] [ReplayFixture.java](../../scripts/deployment/b2_data_transition/ReplayFixture.java) calls the actual WI044 B2TrialWorkGate, B2TrialErasureService and B2TrialService in isolated JVMs. No Spring web startup, login, provider, message, attachment or scheduled task. Uses a synthetic known password-hash sentinel in the internal post-authentication method. No payment rows or file references for the withdrawing user. The file lease uses the disabled continuity guard for a DB-only fixture. Never ship the fixture or use it on an operational target.
- [x] WI040 PilotBridge, Fixture, PilotMaintenance, guard and WI049 shadow remain unchanged. Kept one consumed claim, seal, all original registration keys in the admitted dump and the distinct external event log for each scenario. The synthetic parent acts as an independent observer in memory, keeping the earlier and latest matching head values outside the restored DB. This exercises logical separation on one computer. It does not prove off-host protection, signature custody or freshness under a site loss.

## Commands and evidence

`python -I -S -B scripts/deployment/b2_data_transition/test_replay.py` on Windows Python 3.14.3 with Java 17 and MySQL 8.0 loopback helpers from [windows_roundtrip.py](../../scripts/validation/synthetic-full-restore/windows_roundtrip.py). Requires the original local WI-20261124-ATS-012 Gradle schema, pinned after CRLF normalization, WI-20261213-ATS-044 reg/libs JAR SHA-256 39825b9c50787f6874ab4a4e826f9c499e97d6f290b194d1cb2d133d036bb876, and the original pilot period inclusive Nov 23 to Dec 22 KST. Reuses WI018 synthetic seed with that day's single download and license. No production inputs, Git command or network outside disposable loopback.

The ignored directory build/WI-20261213-ATS-053 contains first.log (initial row and replay test) and counters.log (adds next-value preservation). No raw rows, key digests or credentials in these logs. The original B1 snapshot remained unchanged. All temporary database services terminated and temporary roots were removed.

| Case | Result |
|---|---|
| Original B1 and tampered or unavailable dump evidence | Refused schema mismatch, post-claim fallback and both bad dump checks |
| Migrated DB before the enrollment transaction committed, external seal present | Both startup and replay refused. The control and member rows were unchanged |
| Admitted snapshot, independent history at admission | All 30 pilots remained pending for reconsent, administrator remained current, unrelated user excluded. No erasures or reconstructed keys |
| Old admitted DB and a later independently retained withdrawal | Startup held. Compared the stale pair separately, observed local eligibility and forced refusal against the independent latest head. Also rejected an old trusted head presented to the latest file. Correct replay erased exactly one, repeat erased zero |
| Snapshot after withdrawal and latest ledger | First replay and repeat erased zero. Both this and the replayed earlier DB matched the post-withdrawal data-only dump byte for byte across the 52-table schema. All 29 other pilots pending. Account, grant, license, download and admitted membership of the withdrawn subject absent |
| Ledger missing or malformed | Constructor or read refused before release |
| Original counters | In this closed test no new IDs were issued after admission. Retained 38 original next values, including an intentional user gap and gaps on the emptied license and download tables. Never use the B1 values for an active system with newer writes |

## Operating boundary and rollback

1. Fence inbound requests, workers, outbound effects and other writers. Authenticate both instances, pinned artifacts, schema, files, approved roster and immutable claim separately. Never automatically remove a claim, clear a seal or register again. A seal is a random batch marker. It cannot recreate the random trial keys.
2. Immediately after one committed admission, before exposure, preserve an authenticated recovery point covering the admitted rows, exact keys, counter metadata and matching files. Verify roster, admission head, every retained row and media, and prove an isolated readback. If the DB did not commit but the seal exists, or no trustworthy copy of committed enrollment survives, keep access blocked. Preserve both instances, pending operations and the independent history for manual reconciliation. A B1 archive alone cannot recover admitted identities.
3. On a later restore, recover the exact authenticated point in isolation, including actual next values for all tables. Verify the latest complete immutable exclusion history independently, including events after the backup. Never use the old matching pair alone as evidence of freshness. An evening witness cannot vouch for later unobserved withdrawals. Hold if the source of the latest events is lost or stale. Only run offline replay with a verified latest head. Reconcile any provider, export, file, closure or held records without replaying external operations. Require zero unresolved work, recheck current identity bindings, consent state and untouched media, then obtain owner checks before routing traffic.
4. This lab proves a bounded synthetic case only. Real current keys, media content, physical host isolation, operator authority, changing consents, transactions after the snapshot and site-loss recovery remain unverified. No transport or action on operating data. Rollback here is to withhold the fixture and keep prior evidence. WI054 owns independent review.

## References

Injected by the WI053 handoff per .claude/config/context-injection-rules.json for sa. Tier 0 core-principles, development-standards, documentation-standards, glossary. Tier 1 security-policy, quality-gates, access-control-policy. Tier 2 AGENTS.md, docs/index.md, React best practices, [ADR-20261212-001](../../docs/adr/ADR-20261212-001-b2-trial-membership.md), REQ003–006, WI029/032/033/038 and [WI040](WI-20261213-ATS-040-evidence-pack.md), [WI044](WI-20261213-ATS-044-evidence-pack.md), [WI049](WI-20261213-ATS-049-evidence-pack.md) for admission, recovery and test boundaries.
