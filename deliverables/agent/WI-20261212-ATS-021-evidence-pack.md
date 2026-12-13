# Evidence Pack · WI-20261212-ATS-021

2026-12-12 KST · SA · local Windows Python 3.14.3 · main 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 plus shared working changes

## Summary and scope

- [x] One shiftable, seven-date KST rehearsal for a successor server calendar, signed results, Windows checks and additive B2 proxy routes. No commissioning.
- [x] Synthetic positive and fail-closed tests with temporary ledger removal and database closure assertions. No existing scheduler, PC enrollment, remote host, provider, application data or Git index changed.

## References and injection

[Handoff](WI-20261212-ATS-021-handoff.md) · [Approved scope](../user/REQ-20261212-ATS-004.md) · [Korean summary](../user/WI-20261212-ATS-021-summary.md). Handoff pointers under .claude/config/context-injection-rules.json for SA, backup architecture and offline tests.

| Tier | Pointers and use |
|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md for governance, implementation, evidence and terminology |
| 1 | docs/policies/{security-policy,quality-gates}.md for custody and checks |
| 2 | docs/index.md current entry, [WI001](WI-20261212-ATS-001-evidence-pack.md) for completed pilot and 14 points, [original commissioning](WI-20261204-ATS-001-evidence-pack.md), WI011/012/014/016 for B2 account and erasure boundaries, [WI020](WI-20261212-ATS-020-evidence-pack.md) for candidate pins, src/main/resources/schema.sql, scripts/deployment/{backup,b2_nginx.py}. The separate synthetic-full-restore scope belongs to WI022/023. |

## Evidence pointers

New files under [successor](../../scripts/deployment/backup/successor/) and the ignored [rehearsal folder](../../build/WI-20261212-ATS-021/). SHA-256 values cover this Windows checkout and generated preview.

| Path | SHA-256 |
|---|---|
| plan.py | 27506b811ecac637f759ec6faf2bc816b18524151cbd863bc7cf8783114483b5 |
| rehearsal.py | 2c3cb0fa604b9f2a4153a0d77560e74b3800cddb02f9fede8cce782d374fa928 |
| test_successor.py | 8543cc74e0d52c64173dce7a7cf1ff0d73931af20519eb8650e5f43ba1047948 |
| historical_regression.py | 36d1c7b9450c08211f180c72b0b58a646427027e1f7247563f00a865c60e3a2a |
| preview.json, ASCII via Set-Content | 7259ede866ba76a79ae841942f6562280113a7c769c65a8033ea9d67623be8b3 |

[Plan](../../scripts/deployment/backup/successor/plan.py) binds the WI020 schema SHA-256, exact sorted 52 names, expected JAR and release inventory digests. It only reads the schema and source modules during rendering. The JAR and inventory hashes are reference pins from WI020. The schedule uses online_scheduled_dispatch.make_daily_policy and window. The timer text lacks an install section and requires a distinct arm marker. The Windows task description is data only. The CLI emits a placeholder ACL. render_b2 retains the existing three input hash gates and all historical blocks, then adds eight exact locations with a new verifier and spool. The proxy test swaps only the private site digest in a synthetic test context and checks byte equivalence after removing the new fragment.

[Rehearsal](../../scripts/deployment/backup/successor/rehearsal.py) reuses test_daily_attached.DailyTests and its mocked Linux owner, path, lock and service backend. dispatch_attached writes actual synthetic scheduler and service claims under a temporary root. The underlying fixture retains the B1 listening-mode proof. The separate Plan.preflight checks 17 B2 settings, TEST and marker declarations, service digest, current observation, idle capture, single writer, independent history and release references. Its inputs are synthetic. This does not establish compatibility of the deployed B1 worker with B2. The 14 prior IDs and all additions are synthetic. The B2 gates require exactly the retained baseline plus each preceding new ID, with 21 distinct IDs after seven successes.

Private module instances of daily_receipt and daily_windows receive the same calendar. No original globals or source files are rewritten. Publisher checks include both ledger identities, configuration, approval and pin hashes, release timing, explicit negative outcomes and an immutable in-memory spool. Each cycle has a random 32-byte in-memory key. PC checks use verify_artifact, the historical poll, evaluate, ReceiptJournal, deliver and finished paths, with the exact new probe marker mapped to the original poller's healthy response. This is an in-process transport with an in-memory SQLite journal and an injected no-op or uncertain sender. Any legacy acceptance status in this disposable database represents a simulated submission. No mail or provider attempt occurred.

## Reproduction and tests

From the repository root, the test skill's focused-test reporting is applied to the existing Python unittest framework for these deployment tools.

```powershell
python -I -B scripts/deployment/backup/successor/plan.py --first 2026-12-13
python -I -B -m unittest discover -s scripts/deployment/backup/successor -p test_successor.py -v
python -I -B scripts/deployment/backup/successor/historical_regression.py
```

The first [run](../../build/WI-20261212-ATS-021/first-run.log) passed 12 of 13. A simulated first-day failure produced HOLD before online-state.json existed. The adapter now requires matching claims plus explicit HOLD with separate reconciliation and no restore for that negative path. Success still requires original state bytes and both completed receipts. The [isolated failed case](../../build/WI-20261212-ATS-021/hold-recheck.log) then passed. [Expanded run](../../build/WI-20261212-ATS-021/recheck.log) passed 14 of 14. [Pre-review run](../../build/WI-20261212-ATS-021/final.log) passed 15 of 15. Counts overlap.

WI024 found that a different well-formed repository ID with a recomputed inner receipt digest could be signed. The new regression [failed before the change](../../build/WI-20261212-ATS-021/repository-before.log) and [passed after correction](../../build/WI-20261212-ATS-021/repository-after.log). The reusable plan.check_release now binds the verified repository ID to the claim-bound configuration before publishing, alongside time and snapshot checks. A mismatch leaves the spool empty and the PC records MISSING_RECEIPT. The minimal status_transfer.clean_state payload includes snapshot ID and capture time only for last_good. A PC cannot independently recover or validate the repository ID from these bytes. The [final successor run](../../build/WI-20261212-ATS-021/review.log) passed **16 of 16** in 4.404 seconds with zero skips.

### Separate history regression

The MA's direct working-tree run of `python -I -B -m unittest discover -s scripts/deployment/backup -p 'test_daily*.py'` passed 15 tests and failed all four test_daily_release_rebind cases at ORIGINAL_BUNDLE_OR_ROLE. These failures remain applicable to this tree. The [isolated diagnostic](../../scripts/deployment/backup/successor/historical_regression.py) confirmed the original guard rejects the current package SHA-256 `5e178cdbaa9dd6ed4a6a1bcb382a57fe18a64dfd5e31c77f1e6aa20f82e17e91`. The pre-existing working copy of backup_runtime.py adds operations_lock_descriptor. Git objects at 0d2299ed and c2cb425 have identical original runtime bytes. Pointing just that package input and runtime import at the temporary original Python file restored exactly `d234459eea7e0eef5ab26bd10a0bf493baa7e1c920190a240c553e9365712237`. The [four unchanged historical tests](../../build/WI-20261212-ATS-021/history.log) passed in 3.636 seconds. The temporary input was removed and the checkout digest rechecked. No archive or private state was copied, and no test or release pin was changed.

Commissioning needs a separately reviewed B2 package and its own custody manifest. The historical package and release tests certify only their original inputs. Neither the repository gate nor the early HOLD handling has been added to the existing worker. In particular, daily_receipt.publish reads online-state.json even on HOLD. Port both checks before relying on the new workflow. Retain the native trusted-file and immutable-publication protections when doing so.

Coverage includes shifted year and leap-day dates, start grace, same-day duplicate and skipped predecessor, old policy ledger preserved, failed claim consumed, changed release, stale B2 proof, snapshot loss or duplication, valid MAC with invalid sequence or late capture, prior signed policy, transport versus missing versus failure, delayed earlier receipt, one uncertain alert with no resubmission and terminal simulated stop. One complete success-to-tampered-poll path also forbids socket construction and subprocess launch. Every cycle checks temporary-directory removal and SQLite closure.

## Native follow-up, risks and rollback

1. Re-select future KST dates only after a separate decision. The example December 13–19 grants no authority. Preserve the previous elapsed timer, old PC task, read-only history, all scheduled and attachment claims, prior verifier, receipts and snapshots. Reconcile the December 6 worker generation and release_history identities before establishing an isolated successor policy ledger with continuous shared ownership, locks and state lineage. The original stable ledger rejects a different identity. Never reset it to permit a new run.
2. Replace the old listening-only assumptions in live_service_capture.EFFECTIVE_MODE and daily_native/observe.py under review. Bind actual WI020 release bytes, runtime services, mode, private bridge, empty continuity state, latest independent erasure authority, writer fencing, SQL rights and all 52 tables. Validate B2TestRelease, BackgroundTasksEnabledCondition and effective configuration privately. The local proof models declarations only. Do not substitute a successful synthetic proof for a native observation.
3. Reconcile the exact 14 prior IDs with the current repository before using this model. The old worker requires seven at commissioning and bounds listings to 7–14. Any drift requires review. Preserve every original point. Require source size below 11,800,000,000 bytes, dump up to 64 MiB, metadata up to 32 MiB, retrieval up to 11,990,000,000 bytes, estimated time at most 1,650 seconds per daily_native/observe.py and per-attempt budget 12 decimal GB. Recheck throughput, disk, storage access, route, current terms and cost. The previous December approval is hard-coded in online_capture.verify_pilot_cost and daily_native/observe.py. Neither that authority nor the old SENS month is extended here.
4. Commission new frozen worker, supervisor, timer, exporter and immutable publication paths with native source and unit pins, access checks and containment. Test the old exact ACL and the new verifier, probe and signed day locations with actual nginx syntax and authenticated/denied HTTPS checks. Original site pins must still match. Never log the private rendered site. Confirm timer and effective TriggeredBy, no catch-up or restart, release before 03:29 and signed result by 03:30. A missed predecessor or failure needs reconciliation before continuation.
5. A future PC adapter must bind private DPAPI enrollment, new Basic and HMAC secrets, exact direct TLS paths, the policy-specific probe, protected journal with baseline IDs and sender approval. Verify pythonw.exe plus hidden child processes, limited interactive logon, StartWhenAvailable, no wake, IgnoreNew, five-minute trigger from 03:35, hourly unresolved rechecks up to eight, one claimed alert per day and self-disable of only the new task. PC sleep, sign-out and power loss defer observation. The test proves no actual trigger, hidden window, provider or inbox behavior. Recheck the first native result and independently accepted receipt after arm.

Rollback of this preparation only requires setting aside the new successor sources and local preview. Preserve evidence. There was no active configuration to revert. WI024 owns independent review after WI021–023.
