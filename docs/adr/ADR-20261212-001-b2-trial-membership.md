---
version: 1.0
last_updated: 2026-12-12
project: ATStudio
owner: SE
category: adr
status: proposed
related_work_item: WI-20261212-ATS-011
---

# ADR-20261212-001 · Explicit admission to the B2 trial

## Context

The [approved request](../../deliverables/user/REQ-20261212-ATS-002.md) covers a local candidate. Existing administrators, unrelated accounts, nonrenewing pilot grants and new trial signups can coexist. A user role, email pattern, account number or cancelled status cannot prove admission or authorize destruction. See the [acceptance matrix](../../deliverables/agent/WI-20261212-ATS-010-evidence-pack.md).

## Decision

Only the B2 classifier activates admission controls. Add [three tables](../../scripts/database/manual-wi20261212-011-b2-trial.sql) to the exact reviewed schema. Seed a single open control row and an empty exclusion ledger outside the backup domain before activation. Do not derive the latest trusted head from a restored database. Readiness requires matching control and exclusion state, no unfinished trial cleanup and a single admission and work gate on the only running B2 instance.

1. An operator must first reconcile the independent issuance roster with a current grant snapshot. During an isolated, quiet cutover, call the internal enrollment service with both sources and the KST snapshot date. It checks all 30 distinct identities, individual plans, nonrenewing grants, original dates (2026-11-23 through 2026-12-22 inclusive), daily quota of five and actual usage. Any drift, incomplete list, prior payment data or replay aborts the transaction. No public enrollment endpoint, automatic inference, or grant creation runs. Hold expired or missing snapshots for separate review.
2. Each trial registration creates a fresh random trial key, account and current-version declaration together. Registration does not verify identity or age. The server records a self-declaration with the accepted terms and collection notice, without receiving a birth date. Email verification is independent. An administrator outside the trial retains its existing role. Other unclassified identities receive no trial access.
3. Recheck current terms and collection-text versions on each authenticated request. A verified pending member can inspect its profile, submit consent, withdraw, log out and access public functions. Refresh or password login may yield a restricted session. Consent submission is serialized with closure and account changes. It records each required policy version once. Marketing is optional and independently revocable. Replaying a completed submission cannot restore marketing. Existing evidence is restricted to the lifetime of the trial identity.
4. The original grant keeps its status, dates and KST usage. No automatic renewal or replacement is allowed. Its expiry prevents both first and repeat downloads even with an existing license. Expiry alone does not trigger erasure. A subsequent user-requested TEST subscription needs a separate completed initial order and a payment for the same holder. No membership or trial right carries into LIVE.
5. The first of withdrawal and trial closure ends trial use. WI012 owns the exclusion record, erasure and recovery. WI017 applies the same gates to background processing. Before restarting a restored copy, isolate it from all traffic, replay external exclusions and reconcile the latest trusted head. A failed write, pause or stale restore must hold access. Public listening remains anonymous during a runtime pause. A refused startup cannot serve traffic.

## Restore and identity boundaries

- The first roster enrollment seals an independent random batch digest as the first external event. The same transaction advances the singleton head. A backup from before enrollment has an empty head. If the external history contains a roster seal, replay must reject that backup without advancing it. A missing commit after sealing therefore requires offline reconciliation. A restored copy cannot recreate the 30 identities with new keys.
- B2 access and refresh tokens carry a distinct purpose and a digest derived from the role-specific trial identity. Existing ordinary access and refresh credentials are eligible only for the original admitted pilot or a protected administrator. An access token must also match the current role. A repeated numeric user ID never makes an old B2 subject valid for a new key. A session from B2 is invalid outside B2.
- New B2 CSV batches omit admin notes. A per-process secret protects keyword scopes, separately for each administrator. A restart invalidates previous keyword lookup. Removing an owned channel first removes only that live foreign key's snapshots. Mixed batches retain unrelated rows and lose the original filter and note. The retired search scope cannot become a status-only result. Historic detached rows without reliable ownership need offline review. The server cannot recall copies already downloaded by an administrator.
- A deterministic local checkout descriptor with no attempted payment, contradictory evidence or corresponding receipt does not require a provider reconciliation. A separate completed order can explain the same agreement's key. Actual or uncertain attempts stay inaccessible until separately reconciled. A restore that still has unresolved work cannot initiate a new provider cleanup through a second close.

## Consequences and rollback

This design adds indexed reads and serializes registration and reconfirmation on the singleton. A single process gate cannot coordinate several application instances. Multiple writers, unreconciled metadata or lost ledger continuity require a fresh decision. A local rehearsal validates the code path only. The operator must approve and test the actual roster, policy publications, protected ledger location, retention and expiry procedures, and restore evidence separately.

To back out before admission, discard only the isolated fixture or retain the additive tables unused. After any admission, stop new traffic and external work first. Preserve the authoritative exclusions and deletion state. Never route trial accounts to a prior unrestricted build, drop populated tables or restore pre-erasure credentials. Reconcile prior users, protected rights and media, then validate the isolated rollback before directing any traffic to it.
