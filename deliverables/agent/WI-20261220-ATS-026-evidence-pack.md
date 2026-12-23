# WI-20261220-ATS-026 · B2 closure and sales transfer

## Summary

2026-12-20 KST. SA designed a one-way transfer to a fresh `sales-release` database. This local design grants no authority to close, transfer, activate, charge or change scheduling.

## Scope and DoD

- [x] Classify 52 baseline and 10 sales tables in dependency order.
- [x] Define source proof, irreversible boundary, destination, recovery and refusal tests.
- [x] Separate static DDL results and past synthetic results from proposed operations.

## Reference documents

[Approved scope](../user/REQ-20261220-ATS-009.md) · [Handoff](WI-20261220-ATS-026-handoff.md) · [Readiness](WI-20261220-ATS-023-evidence-pack.md) · [Operator summary](../user/WI-20261220-ATS-026-summary.md)

| Tier | Injected references | Use |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Approval, code conventions and reporting |
| 1 | docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md | Evidence, isolation and custody |
| 2 | docs/templates/{eval-report-template,requirements-request-template,wi-subagent-handoff-template}.md, docs/index.md | Handoff and historical context |

SA design, tiers 0 and 1 in `.claude/config/context-injection-rules.json`. The November index is historical. [December inventory](WI-20261219-ATS-019-evidence-pack.md) and [closure checks](WI-20261220-ATS-011-evidence-pack.md) provide later evidence.

## Evidence pointers and transfer matrix

Use [core](../../src/main/resources/schema.sql) on an empty target only. Review a separate migration bundle in this order, [orders](../../src/salesCandidate/resources/sales-order-evidence.sql), [licenses](../../src/salesCandidate/resources/sales-license-evidence.sql), [refund](../../src/salesCandidate/resources/sales-refund.sql). These are candidate references, not release installers. Stage DDL separately from transactional transfers. Keep FKs enabled. Compare complete expected definitions, indices, nullability and constraints before loading. After any DDL failure isolate the incomplete target. Never apply fresh DDL on B2. No unconditional seed overlay.

The matrix lists DDL line numbers and distinct direct FK parents in creation order. Copy preserves approved catalog content. Project transforms specified fields. Review imports approved rows only. Hold means zero target rows, no blanket deletion or indefinite retention. Preserve non-trial data at source and resolve conflicts before proceeding. Any legitimate outstanding non-trial customer, entitlement, balance or retained claim requires explicit disposition and continuity proof before proceeding. Fresh uses only the schema default. Empty applies only at first initialization. Derive uses the verified catalog.

| Table | DDL line | FK parents | First target | Required action |
|---|---|---|---|---|
| `users` | 24 | — | Project | Approved admin and catalog owners only. Preserve IDs, reviewed role and status. No trial identity, refresh token or silent new privileges. Require fresh authentication. |
| `subscriptions` | 51 | — | Review | Approved plan IDs, quotas, price and scope version. Use one reviewed price source, never overlay seed pricing. |
| `tags` | 74 | — | Copy | Preserve ID, name and kind. |
| `social_accounts` | 95 | users | Hold | No transfer of trial links. Require an approved login path for each retained principal before switch. |
| `user_consents` | 113 | users | Hold | No assumed agreement to sales policies. Capture effective versions on new acceptance. |
| `user_subscriptions` | 130 | users, subscriptions | Hold | No pilot grants or pending renewals. Genuine outstanding rights require resolution before launch. |
| `company_certifications` | 155 | users | Hold | No carried business approval. Re-verify applicants. |
| `company_certification_documents` | 175 | company_certifications | Hold | Private evidence only under an approved retention purpose. No orphan files. |
| `company_certification_audit_logs` | 194 | company_certifications, users | Hold | Preserve required evidence separately before closure. |
| `tracks` | 219 | users | Project | Preserve IDs, ownership, metadata, generation, original and listening keys. Reconcile activation, processing and counters below. |
| `playlists` | 256 | users | Hold | Exclude trial libraries. Resolve protected owners and thumbnail sharing first. |
| `whitelist_channels` | 275 | users | Hold | No channel privileges. Verify external removal obligations separately. |
| `whitelist_export_batches` | 303 | users | Hold | Account for mixed batches and copies outside the database. |
| `whitelist_export_items` | 320 | whitelist_export_batches, whitelist_channels | Hold | Reconcile owner and batch before closure. No automatic resubmission. |
| `questions` | 350 | users | Hold | Trial inquiries stay out of the sales inbox. Resolve outstanding support. |
| `notices` | 371 | users | Review | Only approved editorial notices with valid authors. Exclude trial campaigns and expired terms. |
| `track_tags` | 395 | tracks, tags | Copy | Exact catalog joins. Validate both parents. |
| `playlist_tracks` | 409 | playlists, tracks | Hold | Exclude trial associations. Preserve referenced tracks. |
| `track_downloads` | 424 | users, tracks | Hold | No trial quota history. Preserve external evidence only when required. |
| `likes` | 441 | users, tracks | Review | Only authorized surviving owner and track pairs. Recount from imported pairs. |
| `licenses` | 456 | users, tracks | Hold | No conversion of trial codes into paid evidence. Resolve any unrelated rights separately. |
| `billing_agreements` | 476 | users | Hold | Reconcile provider state and authorized TEST retirement. No reusable billing links. |
| `payment_orders` | 514 | users, subscriptions, user_subscriptions, billing_agreements | Hold | Resolve unknown orders against provider evidence before closing. |
| `subscription_payments` | 558 | users, user_subscriptions, subscriptions, payment_orders, billing_agreements | Hold | Cross-check amount, reference and result. No trial revenue. |
| `payment_settlement_import_attempts` | 585 | users | Hold | Close outstanding imports. Keep necessary audit separately. |
| `payment_settlements` | 613 | payment_orders, subscription_payments, users | Hold | Reconcile unmatched, ignored and linked rows. No synthetic settlement. |
| `payment_refunds` | 661 | subscription_payments, payment_orders, users | Hold | Resolve pending and ambiguous cancellations without duplicate requests. |
| `payment_entitlement_corrections` | 724 | payment_refunds, subscription_payments, payment_orders, user_subscriptions, users, subscriptions | Hold | Verify resulting rights and adjustments before retirement. |
| `payment_reconciliation_incidents` | 789 | payment_orders, billing_agreements, users | Hold | Unresolved incidents block completion. |
| `payment_receipts` | 839 | payment_orders, subscription_payments, users | Hold | Retain required source evidence separately. No paid receipts from TEST. |
| `payment_operation_audit_logs` | 870 | users, payment_orders, subscription_payments, payment_reconciliation_incidents | Hold | Separate justified audit records with restricted access and expiry. |
| `answers` | 928 | questions, users | Hold | Exclude inquiry replies. Protect unrelated author accounts. |
| `question_attachments` | 946 | questions | Hold | Check shared paths and retention before disposal. |
| `notice_attachments` | 965 | notices | Review | Only attachments of selected notices with verified file bytes. |
| `albums` | 984 | users | Project | Preserve IDs, creators, activity, metadata, artwork and ordering semantics. Recount likes. |
| `album_tracks` | 1004 | albums, tracks | Copy | Preserve joins and sequence. Check parent identities. |
| `album_likes` | 1020 | users, albums | Review | Only authorized surviving owner and album pairs. Recount from imported pairs. |
| `email_verification_tokens` | 1035 | users | Hold | Invalidate trial links. Issue new sales verification tokens only. |
| `password_reset_tokens` | 1054 | users | Hold | Retire previous reset links. No carryover. |
| `site_settings` | 1074 | — | Review | Allowlist reviewed editorial settings. Exclude B2 listing selector and obsolete trial instructions. |
| `admin_operation_audit_logs` | 1088 | — | Hold | Review actor and subject references even without FKs. Keep justified audit separately. |
| `admin_subscription_corrections` | 1111 | user_subscriptions, users, billing_agreements, subscriptions | Hold | Resolve pending adjustments. No inherited entitlement. |
| `storage_mutations` | 1173 | — | Hold | Resolve every non-DONE operation before freezing. No cleanup authority over old roots. |
| `billing_mail_notices` | 1203 | users | Hold | Reconcile in-flight and unknown sends. No replay into sales. |
| `subscription_price_changes` | 1223 | subscriptions, users | Hold | Reapprove schedules and prices in the target separately. |
| `subscription_price_decisions` | 1237 | users, subscription_price_changes | Hold | No implied assent to a new price. |
| `mail_campaigns` | 1250 | subscriptions, users, notices | Hold | No inherited campaign triggers or audiences. |
| `campaign_recipients` | 1274 | mail_campaigns, users | Hold | No copied recipient list. Reconcile pending deliveries. |
| `marketing_choices` | 1286 | users | Hold | No carried opt-in. Apply suppression obligations independently before any future campaign. |
| `b2_trial_control` | 1297 | — | Fresh | Schema creates one initial row. Preserve closed authority outside sales, never rewrite the source. |
| `b2_trial_members` | 1305 | users | Hold | Source roster must drain to zero after closure. Re-registration required. |
| `b2_trial_file_cleanup` | 1333 | — | Hold | Both source pending work and destination rows must be zero. |
| `sales_order_quote` | 2 | — | Empty | Validate future orders against their actual buyer and plan. |
| `sales_order_consent` | 15 | sales_order_quote | Empty | Future acceptance belongs to one quote. |
| `sales_order_period` | 21 | sales_order_consent | Empty | Future period requires consent and valid subscription. |
| `sales_order_terms` | 29 | — | Empty | No inherited renewal or upgrade terms. |
| `sales_payment_period` | 41 | — | Empty | No pre-granted paid history. |
| `sales_recording` | 2 | — | Derive | Verified recording register only. See catalog gate. |
| `sales_license_period` | 10 | sales_order_period | Empty | Require future paid order, license and matching sound recording. |
| `sales_entitlement` | 38 | — | Empty | No inherited purchase windows. |
| `sales_entitlement_decision` | 49 | sales_entitlement | Empty | Check future refund, correction and order alignment. |
| `sales_refund_case` | 2 | — | Empty | No transferred TEST refund claims. |

## Proposed execution and recovery contract

1. **Plan in isolation.** Use independent TEST and LIVE DBs, roots, provider identities, backup namespaces and signed external records. Never promote TEST transactions or copy their identity bindings. Use synthetic rehearsal first. Constrain the future single-use operator tool to one environment, source, target, release hash and authorized action. No public endpoint. Record run ID and compare-and-set progress outside both application DBs. Keep a separate single-writer lock. Fail closed on ambiguous identity or lost authority.
2. **Freeze before final observation.** After notice, drain access, writers, mail, payments, workers and in-flight streams. Keep outbound work paused. Interlock with the actual backup process and storage mutation barrier. No unresolved pins, pending conversions, active claims, unfinished journal work or unexplained files. Take and independently restore a consistent final safety point with paired DB and both roots, then verify release of the capture lease before cleanup needs mutation access. Maintain writer exclusion throughout. Reject any source drift. Preserve durable hashes of the release, exact DDL, table populations and row multisets, file map, roster and payment disposition outside the recovery point. Use purpose-limited restricted storage for required records with approved expiry.
3. **Authorize closure separately.** Compare PILOT and SIGNUP with an independent expected roster, including missing members. Prove administrator and owner identities, editorial ownership, grants and references. Reject unexplained rows or mixed sales tables. Inventory pending order and key states, partial refunds, receipts, mail, external exports and audit before removal. Resolve unknown provider results by lookup only. No speculative retries. Block unapproved external effects. A trial key cleanup can occur on initial closure. Require retirement evidence first or separately approved provider handling. See [records](../../src/main/java/com/atstudio/atstudio/service/B2TrialRecords.java#L19).
4. **Close once.** A future dedicated process needs a ready B2 gate on the 52-table source with all other writers excluded. Bind [preview and closeTrial](../../src/main/java/com/atstudio/atstudio/service/B2TrialErasureService.java#L92) to unchanged control and roster digest, plus separate evidence from steps 2–3. Treat any possible ledger append as irreversible until reconciled. A committed CLOSE may precede per-owner completion. On interruption compare external latest history with current DB and independent close proof. Use only the offline replay path with verified latest head where applicable. Replay skips external key removal. Never issue a second close to repair an uncertain outcome. Require matching closed control, zero held, zero roster, zero queued files, retired TEST authority and verified protected rows and files. Preserve the independent erasure history. A restored B2 archive always replays that history offline before further handling.
5. **Project and validate.** Build the fresh target under HOLD. Load allowlisted records by the matrix. Keep IDs and avoid reuse of prior identities, order and license references. Set reviewed generator high-water marks before serving requests. Invalidate all prior login and link contexts, use separate session authority and prove intended administrator login remains possible. Compare exact projected field digests and row multiplicities for each table, including explicit zeros. Validate application-level joins and owner scope independently. Four sales FKs are internal only. Test order, buyer, plan, agreement, payment, period, correction and license consistency again on nonempty restored data.
6. **Catalog gate.** Both B2 and sales use active status. [B2 packaging](../../src/main/java/com/atstudio/atstudio/config/B2TestRelease.java#L25) rejects listening and pilot modes. [Track selection](../../src/main/java/com/atstudio/atstudio/service/TrackService.java#L186) applies selected IDs only in listening mode. Any B1 list is historical context only. Compare actual pre-cutover B2 visibility and existing evidence links against source and target activation and playback readiness separately. Hold unexplained differences and preserve IDs and links. Copy verified referenced bytes into independent [public and private roots](../../docs/design/runtime-storage-operations.md#root-rules). Compare canonical root, relative path, length, hash, generation and all referencing owners. Preserve shared files once, isolate unexpected files for review, never serve originals statically. Check stream selection, range playback and thumbnail/attachment ownership. Record every saleable track from the rights holder's verified register by exact ID, generation, original SHA-256 and real ISRC. Reject invented codes, ambiguous joins and missing bytes. Missing identity on a linked track holds transfer while current listening remains available. Keep new tracks inactive until verified. Preserve old bytes and license evidence under approved retention. [Repeat checks](../../src/salesCandidate/java/com/atstudio/atstudio/service/SalesLicenseEvidence.java#L101) can refuse changed generation, hash or ISRC. After license issuance prohibit generation changes under the original track ID even for identical bytes. Metadata or cover edits retain generation. Register a different recording under a new track ID. Block unverified offers. If offer scoping is unavailable, hold checkout globally.
7. **Initialize once before any paid activity.** Check initial B2 singleton (id 1, null closure, all-zero head), empty membership and cleanup, empty nine sales transaction tables and verified recording coverage. Never manufacture that state by clearing B2. Reserve a unique launch in the independent journal bound to target identity, source closure, release and manifest. Under the same MySQL transaction insert a unique receipt in a separate InnoDB control schema on that instance and reset target track plays and downloads to zero, recomputing both like counts from surviving pairs. No DDL inside this transaction. Commit once and attest completion externally before accepting traffic. Include control receipt in consistent protected backup and restore, outside the 62-table application inventory. On timeout or disagreement hold, inspect both receipts and reconcile. Never reset again based on counts or missing restored receipts. [Fixture precedent](../../src/test/java/com/atstudio/atstudio/service/B2TrialErasureMysqlFixture.java#L378) uses only disposable local control.
8. **Recover, then restrict.** Require a first sales backup and isolated recovery matching source projection, control and external evidence. Block trials, stale sessions, outbound sends, worker duplication and unapproved originals. Verify protected identities and links. RESTRICTED permits only approved checks under the correct environment. OPEN needs independent operational acceptance. Subsequent startup and recovery verify environment, immutable launch identity, current restore lineage, ongoing recording and transaction invariants, and latest independent erasure decisions. Paid rows and genuine new counters must survive. Never repeat the empty-state check or initializer as a normal boot action.

## Commands and tests

Local Windows `main 2076274` with uncommitted work. Read only DDL and source with Python, rg and Get-Content. Parse each CREATE TABLE body and its REFERENCES targets in the four files above. Assert each parent precedes its child. Compare first-column identifiers, line numbers and distinct parents to the matrix. 52 + 10 unique tables, 104 + 4 FK declarations, 90 distinct child-parent pairs. No FK crosses between the two sets. No schema was installed.

Future synthetic acceptance must cover roster omissions, changed plan, unknown provider result, shared files, pending journal, extra tables, wrong-generation audio, missing ISRC, stale closure, interruption before and after each receipt, post-launch counts equalling pilot counts, repeat starts, restore from pre-closure media and new paid activity. Require HOLD on inconsistency and no duplicate side effects. Historical [rehearsal](WI-20261220-ATS-012-evidence-pack.md), [sales restore](WI-20261220-ATS-019-evidence-pack.md) and [second copy](WI-20261220-ATS-022-evidence-pack.md) do not validate this new procedure.

## Risks and rollback

Before any irreversible action resume the original release only after proving unchanged authority, data, task ownership and pending operations. After closure retain HOLD and use only an erasure-consistent recovery with compatible code. After any sales activity preserve all new writes, stop charging and reconcile with the provider. Never replace the ledger with the safety point. Independent custody, physical capacity, actual cutover and restore time remain unverified. Only this design and its summary changed. Return to WI027 for integration.
