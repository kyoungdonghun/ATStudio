# Evidence Pack: WI-20261220-ATS-011

## Summary

2026-12-20 KST, cr, Windows local main 2076274 plus the shared worktree. [REQ](../user/REQ-20261220-ATS-004.md) stage 8. Closure alone cannot authorize reuse of the trial database for sales.

## Scope / DoD Check

- [x] Reconcile the [52-table disposition inventory](WI-20261219-ATS-019-evidence-pack.md) and [operational gates](WI-20261219-ATS-020-evidence-pack.md) with current closure code and 10 candidate additions.
- [x] Provide offline rejection checks. This review owns only this pack and the [summary](../user/WI-20261220-ATS-011-summary.md). WI010 owns MySQL behavior tests.

## Reference Documents (Tier 0-2)

[Handoff and full input paths](WI-20261220-ATS-011-handoff.md), cr review per .claude/config/context-injection-rules.json. Injected references by tier follow.

| Tier | Inputs | Purpose |
|---|---|---|
| 0 | core-principles, development-standards, documentation-standards, glossary, evidence-pack-standard | Scope and evidence |
| 1 | security-policy, quality-gates, access-control-policy | Preservation and access |
| 2 | eval-report-template, docs/index.md, WI-20261220-ATS-003 through 006, api-spec, docs/ui, react-best-practices/AGENTS, frontend-standards | Candidate and mail context |

## Evidence pointers and stop conditions

Java names below resolve under src/main/java/com/atstudio/atstudio/service. Apply the prior 52-table ownership inventory before closure. Freeze writes, workers, delivery and external access. Verify a signed-off roster and file manifest independently of preview. Reject unknown provenance, any sales data or mixed schema before erasure.

1. B2TrialErasureService.java 91–177,189–209 binds the control head and trial keys. A changed order can leave preview unchanged. Verify payment state separately. B2TrialRecords.java 19–57 guards roster membership, role and editorial ownership. Reject orphan roster entries, shared creator conflicts and unexplained nonmembers. Preserve administrators and compare their identity and permissions separately from audit rows targeting trial users, which lines 107–113 and 189–201 can delete. Obtain retention decisions first.
2. Disable and erase commit separately. Member mail, campaign recipients and linked operator notices can disappear before an unresolved owner is held. Inventory already claimed or exported mail, detached CSVs and unlinked notices separately. Preserve unknowns offline. See B2TrialRecords.java 40–57,68–130,203–210 and [mail review](WI-20261220-ATS-003-evidence-pack.md).
3. Uncertain provider outcomes, READY payments, unfinished refunds or corrections, open incidents, settlements and key residue block clearance. The narrow unsubmitted IN_PROGRESS exception requires all predicates in B2TrialRecords.java 149–187. Never classify by status alone. Initial close can call key cleanup for an eligible agreement. Replay skips that call. Reconcile existing evidence before any separate provider decision. A held account can already be masked and stripped of library data. Compare durable ownership and payment references, allowing a regenerated alias.
4. B2TrialFiles.java 36–121 and B2TrialRecords.java 84–102 require checking both storage roots, shared references, company recovery work and queue receipts. Compare protected bytes and catalog generations against the frozen manifest. The user fixed the counter policy. Once only, at formal sales launch after trial closure, set track download_count and play_count to zero and reconcile tracks.like_count and albums.like_count to surviving likes and album_likes per owner object, including zero. Never reset counters on withdrawal or restore. Verify the launch record before any retry to protect genuine sales activity. This review executed no reset.
5. A committed closed marker can precede member or file failure. Require a matching independent latest closed ledger head, zero held owners, zero pending files and matching protected manifests on repeat. Reject a second close. Restore an older isolated snapshot with the latest independent authority and replay before any access. Confirm no resurrected sessions, rights, files or messages. Never derive the trusted head from that snapshot. B2TrialErasureService.java 110–132 only resumes an open trial. The 52-table guard in scripts/validation/synthetic-full-restore/b2_ledger_roundtrip.py:145 and open-trial requirement in scripts/deployment/b2_evening_live/server_worker.py:162–174 cannot certify a closed archive or sales recovery.

## Offline clone checklist

Use a frozen, disposable, synthetic clone only. Compare exact table names and DDL against the reviewed scripts first. Reject missing, unexpected or duplicate objects even at the expected count. Run the first block on the closed 52-table clone. Expect one valid control row, no members, no queued files and no unexplained changes from protected baselines. Counts alone cannot detect replaced identities or files.

```sql
SELECT COUNT(*) AS controls, COUNT(CASE WHEN id=1 AND closed_at IS NOT NULL THEN 1 END) AS closed_controls
FROM b2_trial_control;
SELECT (SELECT COUNT(*) FROM b2_trial_members) AS remaining_members,
       (SELECT COUNT(*) FROM b2_trial_file_cleanup) AS pending_files,
       (SELECT COUNT(*) FROM users WHERE role='ADMIN' AND is_deleted=0) AS active_admins,
       (SELECT COUNT(*) FROM users WHERE role='USER') AS other_users,
       (SELECT COUNT(*) FROM payment_orders) AS orders_left,
       (SELECT COUNT(*) FROM billing_agreements) AS agreements_left,
       (SELECT COUNT(*) FROM billing_mail_notices) AS notices_left,
       (SELECT COUNT(*) FROM campaign_recipients) AS recipients_left,
       (SELECT COUNT(*) FROM licenses) AS licenses_left;
```

Use a separate clean 62-table candidate before any sale or fixture injection. scripts/validation/sales_candidate_loopback.py:244–250 loads schema and seed, then sales-order-evidence.sql (5), sales-license-evidence.sql (4) and sales-refund.sql (1) from src/salesCandidate/resources. [WI007](WI-20261220-ATS-007-evidence-pack.md) tested a populated sandbox. Its grants must stay isolated. Require zero transaction evidence below on the clean baseline. Only verified catalog mappings may populate sales_recording. Compare every sellable recording with independent ISRC and file hashes before enabling sales.

```sql
SELECT (SELECT COUNT(*) FROM sales_order_quote)
     + (SELECT COUNT(*) FROM sales_order_consent)
     + (SELECT COUNT(*) FROM sales_order_period)
     + (SELECT COUNT(*) FROM sales_order_terms)
     + (SELECT COUNT(*) FROM sales_payment_period)
     + (SELECT COUNT(*) FROM sales_license_period)
     + (SELECT COUNT(*) FROM sales_entitlement)
     + (SELECT COUNT(*) FROM sales_entitlement_decision)
     + (SELECT COUNT(*) FROM sales_refund_case) AS transaction_rows;
SELECT COUNT(*) AS unmatched_recordings FROM sales_recording r
LEFT JOIN tracks t ON t.id=r.track_id AND t.audio_generation=r.audio_generation
WHERE t.id IS NULL;
```

## Commands and tests

git rev-parse HEAD, git status --short --branch, rg and Get-Content inspected current source. Python -B parsed CREATE TABLE declarations and REFERENCES targets. The 52 base and 10 additional names are unique and disjoint. All four declared candidate foreign keys point inside the additional set. B2TrialRecords has no sales table references. A quote linked only by user_id could survive owner erasure. No production defect or deployed mixed schema was established.

Python -B with sqlite3 in memory tested the four SELECTs against simplified columns only. The first parser assumed ENGINE suffixes and missed three tables. Splitting on CREATE TABLE produced all 62. Empty fixture returned all zeros. Adding one closed control, one orphan quote and one unmatched recording returned (1,1), nine zeros, 1 and 1 respectively. This checks query logic only. MySQL constraints and service execution were outside this review.

MA follow-up, 2026-12-20 00:50 KST, Windows, fresh isolated MySQL via windows_roundtrip.database. The first assertion expected all zeros and missed the open singleton inserted by src/main/resources/schema.sql:1303. MA corrected the expectation and verified all four SELECTs. Control counts moved from (1,0) open to (1,1) closed. All nine other base counts were zero. After adding the ten sales tables, transaction_rows and unmatched_recordings were both zero. Cleanup reported CLEAN. This validates the checklist against synthetic MySQL data. WI010 covers service behavior separately.

## Risks and rollback

No operational data, provider, backup or schedule was accessed. Keep the closed archive isolated. Require separate clean sales restore, credential and session isolation, worker review, and download and billing holds through rollback. Reject stale trial fallback. Withdraw these two documents only to revert this review.
