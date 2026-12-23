# WI-20261212-ATS-001 · End of the seven-night pilot

**QA observation, 2026-12-12 KST.** The December 5–11 receipt and stored snapshot checks passed for all seven dates. The finite policy has expired. Its Windows observer is disabled and its VPS timer has no future event. B2 needs a successor for both roles.

[Approved scope](../user/REQ-20261212-ATS-001.md) · [Handoff and Tier 0–2 inputs](WI-20261212-ATS-001-handoff.md) · [Reader procedure · public summary](../../docs/registry/git-checkpoint-20261223.md#december-6-and-7-recovery-inputs) · [Release binding · public summary](../../docs/registry/git-checkpoint-20261223.md#december-6-and-7-recovery-inputs) · [User summary](../user/WI-20261212-ATS-001-summary.md)

## Dated evidence

The Windows QA reader checked the local private SQLite journal at 16:39:19–20 and performed seven authenticated HTTPS GETs. Each returned HTTP 200 and the exact 441 bytes in the named accepted slot. The native review used the same seven SHA-256 digests and matched each full ID against the storage inventory. Times below are KST on the indicated day. The publication interval includes validation and release.

| December | Sequence | Snapshot prefix | Captured | Signed publication | PC verified | Polls | Alert |
|---|---:|---|---|---|---|---:|---|
| 05 | 1 | `0aef33ee6939` | 03:00:06 | 03:17:38 | 03:37:19 | 1 | — |
| 06 | 2 | `52962c284702` | 03:00:06 | 03:17:56 | 11:35:26 | 1 | — |
| 07 | 3 | `2b1944e24041` | 03:00:06 | 03:17:07 | 19:06:08 | 1 | — |
| 08 | 4 | `fe462ee97975` | 03:00:06 | 03:16:40 | 18:46:43 | 1 | — |
| 09 | 5 | `aaafe1b2bb5c` | 03:00:06 | 03:20:34 | 18:34:16 | 1 | — |
| 10 | 6 | `62cab39ab682` | 03:00:06 | 03:16:58 | 22:02:18 | 2 | TRANSPORT_UNKNOWN, SENS_ACCEPTED |
| 11 | 7 | `1764623460db` | 03:00:06 | 03:23:22 | 19:47:17 | 2 | TRANSPORT_UNKNOWN, SENS_ACCEPTED |

1. Use SQLite URI mode `ro` and `PRAGMA query_only=ON` on the existing PC journal. `quick_check` returned ok, with seven accepted slots and `finished(db) == True`. Use the [existing enrollment and reader](../../scripts/deployment/backup/daily_windows.py#L55) without creation, then verify both stored and fetched bytes with `verify_artifact` and [evaluate](../../scripts/deployment/backup/daily_windows.py#L87) using a separate in-memory journal. Check all HMACs, source, target, day, sequence, capture window, COMPLETE, maintenance false and unique full IDs. No polling, enrollment change or mail dispatch occurred.
2. The [PC poller](../../scripts/deployment/backup/daily_windows.py#L113) stores the latest observation and cumulative count. Its transport category combines an unsuccessful probe, unexpected HTTP result and connection errors. The first poll time and exception are overwritten or absent. Task Scheduler operational history was disabled. A PC network connection was observed on both evenings, but attribution to a particular transport failure is unproven. The two SENS acceptances do not establish inbox delivery. The original enrollment drill is excluded.
3. The MA observed `python -B scripts/deployment/backup/daily_native/manage.py status` on the pinned host. At 16:42 the MA independently observed timer `ActiveState=active`, `SubState=elapsed`, `NextElapseUSecRealtime` empty, and `LastTriggerUSec` corresponding to 2026-12-11 03:00 KST. The worker returned success and was inactive. The armed flag is historical. [Unit schedule](../../scripts/deployment/backup/daily_native/install.py#L103) and [receipt dates](../../scripts/deployment/backup/daily_receipt.py#L20) cover December 5–11. The deployed policy expired at 03:29 KST on the 11th. Windows `Get-ScheduledTask` returned Disabled and Enabled false for the matching task. `Get-ScheduledTaskInfo` showed last run 2026-12-11 19:47:47 and exit 0. The [normal completion branch](../../scripts/deployment/backup/daily_windows.py#L245) disables this task. A computed repetition time on a disabled task cannot establish monitoring coverage.

## Native read-only witness

At approximately 16:42 QA used the [local fixed witness](../../build/WI-20261212-ATS-001/audit_completed.py), SHA-256 `d665397a682f1797ef508d9bdf22b2ca84690b84235320e10819ca331ead6a61`. Its syntax and absence of file and object mutation calls were checked locally. Run only through the approved pinned operator transport, using isolated Python with bytecode disabled and the exact reviewed source digest as in [the existing loader](../../scripts/deployment/backup/daily_native/manage.py#L52). The witness binds the installed December 6 candidate worker to the archived ZIP `be9994bc8b230c445bdb5472ec7420ef30180267a051bbcaf762e3ff85e47703`, checks custody and effective service identity, and reads the existing internal repository through its scoped backup configuration. Private values and raw restic output remain on the host.

The internal paginated object inventory and the authenticated restic snapshot list with locking and caching disabled matched. The original seven snapshot IDs and the seven distinct IDs in the signed receipts were disjoint and present, with zero additional points. There were 635 objects totaling 10,334,361,463 bytes. The [commissioning baseline](WI-20261204-ATS-001-evidence-pack.md) was 10,287,336,584 bytes. The increase was 47,024,879 bytes. This is total stored byte growth over the period. It does not establish billing or a guaranteed future increment.

The shared operations lock had no holder at either observation. The repository had no lock object. The application continuity record matched the empty checksum, mailbox request/claim/response sets matched and zero capture records had a nonterminal status. These are point-in-time observations. The [publication protocol](../../scripts/deployment/backup/daily_receipt.py#L35) and [release projection](../../scripts/deployment/backup/online_monitor_evidence.py#L10) require the prior inventory, content, helper termination and release checks. The current audit checked signed results and snapshot metadata. A fresh database restore, a full file hash replay, a live write test and current DB journal counts remain separate.

## Handoff and rollback

The audit issued read requests only. No remote install, service start, lock acquisition, new backup, restore, cleanup or schedule change occurred. There is no state to roll back. Before relying on continuing coverage, commission a successor with the actual B2 release identity, preserved historical receipts, matching monitor dates, retention and cost controls. Then verify the next scheduled capture and independent receipt. The local witness is tied to this completed deployment and should remain historical evidence after cutover.
