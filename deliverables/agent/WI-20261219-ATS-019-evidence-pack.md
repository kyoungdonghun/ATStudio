# WI-20261219-ATS-019 · B2 data exit inventory

## Summary and scope

2026-12-19 KST. SA desk audit of main 2076274 and available local completion records for REQ-20261219-ATS-008. No database, customer, remote system, external provider or backup was accessed. No closure, replay, deletion or payment was attempted. Production counts and residual data remain unknown.

- [x] Map all 52 schema tables once by disposition and distinguish owners, shared data and conditional holds.
- [x] Trace closure, restore and admission boundaries, then identify sales cutover tests.

## Reference documents

Inputs follow WI-20261219-ATS-019-handoff.md and .claude/config/context-injection-rules.json, SA audit. Tier 0 covers core principles, development and documentation standards and glossary. Tier 1 covers security and quality gates. Tier 2 includes docs/index.md, REQ-20261104-ATS-002, REQ-20261212-ATS-001/002, REQ-20261213-ATS-019 and WI-20261213-ATS-130. The latter confirms the download hold at the proxy. It changes no stored entitlements.

## Evidence pointers and table census

Source is src/main/resources/schema.sql at lines 24–1340. R denotes src/main/java/com/atstudio/atstudio/service/B2TrialRecords.java. Actions below describe reviewed logic or required review, never a blanket deletion plan. Ownership must be pinned to the trial roster before any change. An unrelated record in the same table stays outside the trial action.

| Group | Tables | Disposition and evidence |
|---|---|---|
| Owners | users, b2_trial_members | Match PILOT or SIGNUP and role USER. Protect admins and unrelated identities. Disable first, delete eligible owners last. An unresolved owner may remain masked. R 19–48, 115–130. |
| Authority | b2_trial_control, b2_trial_file_cleanup | Keep the closure head and completion marker with the restricted archive. Drain the file queue and prove it empty before releasing a clean baseline. Never clear a closed marker to reopen. B2TrialErasureService 98–132, 177–241. |
| Catalog | tracks, tags, track_tags, albums, album_tracks | Preserve owners, IDs, active state, joins, originals, playback copies and artwork. Block ownership overlaps. Reconcile aggregates separately. R 19–30, schema 219–251, 984–1019. |
| Shared editorial | notices, notice_attachments, site_settings | Preserve unrelated content and shared files. Review dated trial notices, settings, author references and attached material for the paid site. R 19–30, B2TrialFiles 104–121. |
| Pricing | subscriptions, subscription_price_changes | Preserve approved product identities. Review seed prices, scheduled test changes and conditions. Do not carry trial instructions forward automatically. Schema 51–73, 1223–1236. |
| Signup and consent | social_accounts, user_consents, marketing_choices, subscription_price_decisions, email_verification_tokens, password_reset_tokens | Remove trial-bound rows under R 45–48, 103–106. Re-register with fresh policies. Review detached rows independently. |
| User library | playlists, playlist_tracks, album_likes, likes, track_downloads, licenses | Remove member-owned relationships and trial proofs. Collect playlist artwork for safe disposal. R 97–102, B2TrialFiles 36–66. A license has no dedicated TEST flag, schema 456–474. |
| Corporate verification | company_certifications, company_certification_documents, company_certification_audit_logs | Remove only owner-linked records, queue eligible private files and hold unclear ownership. R 75–96. |
| File journal | storage_mutations | Only completed company mutations checked against the account key prefix are cleared here. Preserve catalog journal and reconcile unfinished or cross-owner work separately. R 84–96. |
| Whitelist | whitelist_channels, whitelist_export_batches, whitelist_export_items | Remove owner-linked items, recompute and sanitize shared batches, remove empty batches. An ambiguous detached export blocks disposal. R 203–210 and B2TrialExports 31–56. Exported CSV copies need separate inventory. |
| Inquiries | questions, question_attachments, answers | Remove owner inquiries, linked answers and attachments, queue files. Shared references retained by B2TrialFiles 87–121. R 72–74. |
| Messaging | mail_campaigns, campaign_recipients, billing_mail_notices | R 19–57 removes linked recipients, member notices and selected operator events. Review campaign masters, unfixed audiences, unattributed events and any claimed or unknown deliveries before enabling paid workers. Schema 1203–1222, 1250–1285. |
| Billing | billing_agreements, payment_orders, subscription_payments, user_subscriptions, payment_refunds, payment_receipts | Disable renewals, reconcile the TEST key and provider outcomes before retiring the settled graph. Never infer a sandbox owner from provider name alone. R 32–46, 135–202. |
| Corrections and payment evidence | payment_entitlement_corrections, admin_subscription_corrections, payment_reconciliation_incidents, payment_operation_audit_logs | Check pending states, unresolved incidents and cross-owner references. The settled path deletes by user or target user. Review any exceptional preservation requirement first. R 148–202. |
| Settlement | payment_settlement_import_attempts, payment_settlements | No blanket cleanup. Any linked settlement holds that owner. Review all imports, including unmatched records and administrator actors. Schema 585–660, R 187. |
| Administrative history | admin_operation_audit_logs | R 107–113 targets selected user, grant and correction rows. Inspect residual free text, indirect references and independently retained evidence. Schema 1088–1110. |

## Commands and tests

Local, read-only inspection using Git HEAD, rg for CREATE TABLE, closeTrial, replay, b2_trial_control and counter updates, and Get-Content on the cited code. Compared group names against schema declarations. The only edited paths are this pack and the companion WI-20261219-ATS-019-summary.md.

- Existing evidence in [WI-20261212-ATS-016](WI-20261212-ATS-016-evidence-pack.md) and src/test/java/com/atstudio/atstudio/service/B2TrialErasureMysqlFixture.java 158–371 covers synthetic withdrawal, replay, closure, held cases and unrelated data. The [pilot admission evidence](WI-20261213-ATS-053-evidence-pack.md) distinguishes the original 30-member roster from unrelated users. The historical roster size does not establish current membership.
- B2TrialService.java 70–109 limits B2 admission. Outside B2, session() returns CURRENT without checking that roster. Reconcile all non-roster users, including legacy tests, before switching. security/JwtTokenProvider.java 123–143 rejects B2-bound tokens outside B2. Test ordinary legacy tokens, refresh sessions and restored IDs independently.
- B2TrialErasureService.java 91–132, 147–238 implements preview, conditional close, durable exclusions and replay. No invocation of closeTrial was found in src/main or scripts beyond its declaration. The plan digest binds the previous head and trial keys, not the payment graph or file contents. Freeze new work and compare independent ownership and payment inventories. A closed head can exist before cleanup finishes. Replay does not automatically repeat provider cleanup. Keep TEST credential access until that reconciliation is complete.
- B2TrialWorkGate.java 52–76 refuses a closed or inconsistent ledger. scripts/deployment/b2_initial_db/Admission.java 74–96 requires an open pilot and pending access after replay. scripts/deployment/b2_evening_live/server_worker.py 162–174 requires an open control row. None of these proves post-closure paid restore readiness.
- R 97–102 removes likes and downloads directly. LikeService.java 50,77 and AlbumLikeService.java 51,73 adjust stored like counts during normal changes. TrackRepository.java 60–62 increments downloads. TrackService.java 180–181 uses stored rankings. No corresponding adjustment in R or schema trigger was found. Compare remaining likes to stored track and album counts. Specify cumulative download and play semantics before attempting corrections. No actual mismatch was measured.

## Risks, verification order and rollback

1. Publish closure notice and reconcile the reachable mail audience. Verify a protected recovery point, independent deletion head, complete roster, shared files, all external artifacts and explicit exceptions. Freeze signup, user changes, mail and billing work. Allow only controlled TEST reconciliation. Hold ambiguous records before irreversible erasure.
2. Rehearse the actual operator entry on an isolated clone with outbound effects disabled or simulated. Exercise plan drift, concurrent actions, provider ambiguity, merged exports, shared files, interruption after ledger append and repeated replay. Require zero unexplained trial remnants, held owners, pending files and unresolved effects. Keep the TEST and paid credential domains separate.
3. Compare catalog IDs, owner IDs, full media path/size/hash, links and unrelated grants. Prove stale access fails and a clean re-registration receives no test privileges. Verify a clean sales backup and independent restore, including a pre-closure recovery point subjected to the latest exclusions before network admission. The release rollback after closure must use sanitized data and a compatible release. Do not revive raw B2 snapshots or a historical ledger.
4. Review external exports, logs, provider records, old recovery points and independent key custody with documented access, expiration and exception policies. No authority to remove those objects follows from this audit.
