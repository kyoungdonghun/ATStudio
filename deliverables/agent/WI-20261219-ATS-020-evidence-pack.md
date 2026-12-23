# Evidence Pack — WI-20261219-ATS-020

## Summary

Docops consolidated the 2026-12-19 KST local sales readiness review. B2 has dated field evidence. Paid opening remains on hold.

## Scope / DoD Check

- [x] Trace all three reviews, identify restrictions, unresolved decisions, candidate tests, cutover order and stop conditions.
- [x] Separate the MA's offline check from prior operator observations and future paid acceptance.
- [x] Produce only this pack and the [Korean decision report](../user/WI-20261219-ATS-020-summary.md).

## Reference Documents (Tier 0–2)

Docops received the following pointers through the [handoff](WI-20261219-ATS-020-handoff.md) under `.claude/config/context-injection-rules.json`. Tiers 0 and 1 govern the review.

| Tier | Pointers | Purpose |
|---|---|---|
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` | Language, traceability and system vocabulary |
| 1 | `docs/policies/{security-policy,quality-gates}.md` | Sensitive data and acceptance scope |
| 2 | `docs/index.md`, `docs/ui/atstudio-front-list.md`, [REQ-20261219-ATS-008](../user/REQ-20261219-ATS-008.md), REQ-20261104-ATS-002, REQ-20261212-ATS-001/002, REQ-20261213-ATS-019, [WI-20261213-ATS-130 · public summary](../../docs/registry/git-checkpoint-20261223.md#december-13-b2-restrictions) | Historical roadmap, trial, consent, download hold and current scope |
| 2 | `frontend/src`, `src/main`, `scripts/deployment`, WI-20261219-ATS-001/004/008/009/013–019 and their dated completion addenda | Current source, operator observations, inventories and evidence below |

## Evidence Pointers

The November 21 index and older UI census predate B2 field results. Use the cited addenda and current source for these conclusions. Java references start at `src/main/java/com/atstudio/atstudio`. Deployment script references start at `scripts/deployment`.

| Work item | Population and acceptance boundary |
|---|---|
| [017 summary](../user/WI-20261219-ATS-017-summary.md) · [evidence](WI-20261219-ATS-017-evidence-pack.md) | 59 route declarations, 56 distinct pages and 16 sidebar destinations. Follow the role matrix for guest, member, business owner, account switches, admin actions and CSV status. The counts describe declarations only. |
| [018 summary](../user/WI-20261219-ATS-018-summary.md) · [evidence](WI-20261219-ATS-018-evidence-pack.md) | TEST-only admission, checkout and signup consent differences, notices, price decisions, manual refund amount and separate grant correction. Reconcile actual offers, agency workflow, renewal, consent refusal, cancellation, partial and full refunds, settlements, mail and restored entitlements. |
| [019 summary](../user/WI-20261219-ATS-019-summary.md) · [evidence](WI-20261219-ATS-019-evidence-pack.md) | All 52 schema tables by disposition. Account-linked erasure, protected owners, exceptions, outstanding external effects, file queues and counters require isolated reconciliation. Actual row counts remain unknown. |

### Release and data boundaries

1. `build.gradle:145–187` makes the sales task depend on the input check. Ordering on plain `bootJar` does not require the check. Only the B2 variant excludes `FixedTrack221*.java` and enforces its marker. Four main maintenance source files and one test were untracked in this worktree. `service/maintenance/FixedTrack221Maintenance.java:22` requires explicit opt-in. Presence alone does not show execution. Build from an approved clean revision, inspect the packaged classes and frontend mode, and reject the trial marker and one-off tools.
2. `check_sales_candidate.py:13–35` requires signup policy binding and returns a production hold even with valid inputs. `toss_sales_preflight.py:20–42` checks formatting, origin and endpoints. `config/B2TestRelease.java:21–50` and `b2_release_check/runtime.py:106–107` restrict B2. Test the actual loaded sales settings with charging disabled, then reject any mixed keys or callbacks. Merchant approval and restricted LIVE verification require separate authority.
3. `b2_nginx.py:161–164` routes downloads to app authorization. `b2_download_hold.py:13–24` applies a separate proxy denial and `frontend/src/config/appMode.ts:5–11` ties the UI pause to B2. Keep both denials on sales and rollback until release approval. Recheck direct and stale clients, range seeking and zero grant changes. `b2_release_check/public_routes.py:10–19` binds trial policies. Replace them with the adopted version and verify enrollment against the published text.
4. `service/DownloadService.java:54–106`, `service/UtilService.java:126–136`, `service/UserSubscriptionService.java:90–100`, `repository/UserSubscriptionRepository.java:40–47`. The ordinary lookup tests state and expiry. The download path additionally checks the start date using Seoul time while ordinary display paths use the system date. Quota queries use different day-end arguments. Exercise future starts, Seoul midnight, expiry, reactivation and same-track retries. Compare grant display to actual enforcement. No live discrepancy was measured.
5. `frontend/src/pages/subscriber/ProfilePage.tsx:499`, `service/UserService.java:179–243`, `entity/User.java:83–86`, `entity/License.java:9–35`. Ordinary withdrawal can cancel billing and subscription state and drop download and license rows. The entity marks deletion and clears refresh state without clearing email or phone there. The license has a user, track and UUID but no plan snapshot. Verify the evidence and retention policy for existing publications before exposing this action. Expiry alone and trial erasure have different paths.
6. `service/B2TrialErasureService.java:21–22,85–98` intentionally restricts closure to offline operations. No production caller was identified in the reviewed source. Require a preview-bound offline entry, interruption and idempotency tests, no unexplained residuals and no protected file changes. Keep network handlers, automatic startup and cron outside the closure path. `b2_evening_live/server_worker.py:162–174` requires an open trial. Prove post-closure backup and replay separately.

### Scheduled work

Before starting one sales worker, reconcile trial orders, pending provider key removals, outstanding notices and campaign audiences. Verify effective deployment flags, clocks and one active scheduler. Source defaults use Seoul time for the following calendar jobs.

| Schedule | Code under `service/` | Verification |
|---|---|---|
| 00:00, 00:10, 00:30 | `SubscriptionScheduler.java:64–97` | Renewals, stale orders and expiry |
| 01:00, 01:15 | `PaymentReconciliationService.java:81–85`, `WithdrawalBillingCleanupCoordinator.java:23,34–36` | Reconciliation and cleanup. B2 skips the withdrawal handler and retry. |
| Hourly at :05 and :10 | `RenewalNoticeScheduler.java:20`, `PricingConsentService.java:138` | Due reminders and price decisions |
| Polling | `mail/BillingMailDispatcher.java:51–55`, `campaign/CampaignDispatcher.java:19` | The general billing queue broadens beyond trial IDs. Confirm recipients and keep ads disabled until approved. |

### Historical field evidence

- [001 · public summary](../../docs/registry/git-checkpoint-20261223.md#december-19-backup-history) records successes on December 13–15 and missing PC clearance on 16–18. The operator updated access and verified the probe on 19. No December 20 extension was approved. Check the final December 19 run at 23:40 KST against the recovery point, released protections and matching PC receipt. A successful probe does not establish that result.
- [004 · public summary](../../docs/registry/git-checkpoint-20261223.md#december-19-cleanup) records removal of track 221 and its two files while preserving 211 other tracks and 423 files. Older recovery points can still contain the test asset.
- [008 · public summary](../../docs/registry/git-checkpoint-20261223.md#december-19-b2-request-tests) and [009 · public summary](../../docs/registry/git-checkpoint-20261223.md#december-19-b2-request-tests) record 720 successful requests in 30 minutes and 228 across two networks, peaking at 12 concurrent requests. These bounded tests do not establish a user ceiling, paid workload capacity or billed usage.
- [013](../user/WI-20261219-ATS-013-summary.md) and [014](../user/WI-20261219-ATS-014-summary.md) record B2 restart settings and an inactive UI fallback. [015](../user/WI-20261219-ATS-015-summary.md) and [016](../user/WI-20261219-ATS-016-summary.md) record isolated drills only. `b2_recovery/restart.py:108,229` and `b2_recovery/fallback.py:24–25,152,253` pin the timer, window or release identities. Do not replay them for sales. Rehearse a compatible sales fallback and independent off-VPS monitoring.

## Commands and outputs

Read-only Git checks `git branch --show-current` and `git rev-parse HEAD` returned main `207627434fa350a8908f9d4eb02d1115a9ce9496`. `git status --porcelain` showed a mixed worktree. `git ls-files --others --exclude-standard -- '*FixedTrack221*.java'` identified the untracked sources above. Use `rg -n` on cited symbols and `Get-Content` on the linked completion entries to repeat the review. This inventory includes local records beyond HEAD.

## Tests

The MA reported 21 passing offline tests from `scripts/deployment` with `python -B -m unittest test_sales_candidate test_toss_sales_preflight test_b2_download_hold test_b2_nginx`. The baseline contract at `test_b2_nginx.py:77–104` normalizes 132 paths and 168 path-method pairs and explicitly skips five controllers. Deployment authorization and paid end-to-end acceptance remain unverified. Docops made no external request.

## Risks and rollback

The documentation edit affects only the two files above. They can be withdrawn independently. Keep purchase admission closed whenever rights, fulfillment, recovery, trial exclusion or payment state is uncertain. Reconcile in-flight work after closing writes and before the final consistent backup. After erasure, use a compatible release over reconciled data. Never restore deleted users or lose LIVE transactions. Stop additional charges and reconcile ambiguous provider outcomes before resumption.
