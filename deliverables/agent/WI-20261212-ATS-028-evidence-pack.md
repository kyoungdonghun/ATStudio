# Evidence pack · WI-20261212-ATS-028

## Summary

CR independently reproduced failures in the WI025 worker ZIP and corrected admission, packaged startup and Java capture checks on 2026-12-12 KST. Windows Python 3.14.3, main 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 with shared local changes.

## Scope and DoD

- [x] Reviewed the historical ZIP without changing it, exercised positive and fail-closed cases in a newly generated flat distribution, retained the before and after evidence.
- [x] Temporary package and synthetic filesystem cleanup assertions passed. No deployment, provider, real accounts or credentials, application DB, timer installation, spending, Git write or repair of history.

## Reference documents

[Handoff](WI-20261212-ATS-028-handoff.md) and [approved REQ](../user/REQ-20261212-ATS-006.md). Injection follows .claude/config/context-injection-rules.json for CR, independent deployment review, required tiers 0 and 1.

| Tier | Pointers and purpose |
|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md for project and evidence conventions |
| 1 | docs/policies/{security-policy,quality-gates}.md for custody and review boundaries |
| 2 | docs/index.md current entry, December 12 WI001/011/012/014/016/020–027, December 4 WI001 for retained history and approval boundaries. Handoff also points to scripts/deployment/backup, scripts/validation/synthetic-full-restore, scripts/deployment/b2_nginx.py and src/main/resources/schema.sql. |

Worker-specific inputs include [WI025](WI-20261212-ATS-025-evidence-pack.md), [prior commissioning](WI-20261204-ATS-001-evidence-pack.md), [Java mailbox](../../src/main/java/com/atstudio/atstudio/service/storage/StorageCaptureMailbox.java) and [continuity state](../../src/main/java/com/atstudio/atstudio/service/storage/StorageContinuityGuard.java).

## Evidence pointers

Historical [WI025 ZIP](../../build/WI-20261212-ATS-025/b2-daily.zip) SHA-256 6aad3b67ddc18c174f1f90ef66b6bdb992c882d9ada24793a4726bd192c576af, custody SHA-256 3747368adbfb609ab87a0152d181a9d803e162f816ccdaddbe8a3950e3f9f3ba, CRC passed. The same archive hash was confirmed after review.

The [before log](../../build/WI-20261212-ATS-028/before.log) records the extracted old ZIP against the original nine cases and six additional tests. Seven assertions failed across those six new cases. The old checks accepted the local REQ and WI references separately, an absent timer trigger, missing release mount coverage during material preparation, a mismatched RELEASE response and a corrupt release marker. A changed witness after repository access was detected only after FREEZE. These are synthetic counterexamples, with no claim of an actual operational incident.

Changed files in [b2_native](../../scripts/deployment/backup/b2_native/) and checkout SHA-256 values at review time

| File | Changes | SHA-256 |
|---|---|---|
| b2_job.py | Fixed-path isolated bootstrap, single-link package custody, canonical arm, private input and mount coverage, executable pins before systemctl, monitored preflight and current window checks | a7696ff904f3fbad6b3500b493a319408e4a8a9f5edc953c86160abebf9f5b6c |
| b2_units.py | Reject duplicate mask PIDs and broad bridge paths. Check effective loaded fragments, pending reloads, overrides, active worker, supervisor and timer linkage | 0bd3b9929097a9324e7597571cb7c1aa3302d9812bb467d06f41ad2a534ce2a1 |
| b2_checks.py | Deny this local REQ through 006 and WIs through 031 on December 12. Check authority shape, repository layout, cache evidence, actual dump, witness and terminal markers | b1c34cef462e0386144fda26abc228d2782fbdec0d723505e717ff112c7a82ce |
| package.py | Scope and heartbeat guards, absolute bounded systemctl reads, reject alternate CLIs, bind invocation to active timer, inject continuity and erasure checks into the packaged capture | b624b46dbbc7e0f675a85e44a36ed7af97008524462a4ce48dbc69756afe57ab |
| test_b2_job.py | Isolated worker, seven-date and failure regressions, synthetic native entry | 6d1de1f4f4f658fab4ec6076cf1645eaddbcace4eab3c6f2ea3e1c62b165f75a |

WI029 supplies the independent observation, frozen dump and Java state helpers. WI030 validates retained records and final publication. The existing source pilot and installation paths remain unchanged. The Java release marker precedes releaseReconciled, so both receipt hashes and the checksum-protected EMPTY state must match before COMPLETE. The target proof binds the observed continuity directory. FROZEN and PINNED checks include the capture identity, with the exact present reference set under PINNED. The synthetic pending-release case keeps a valid release marker and response with stale pins and requires HOLD.

## Commands and tests

Run the focused Python unittest from the repository root. The test skill's reporting convention is used for this deployment module.

```powershell
python -I -B -m unittest discover -s scripts/deployment/backup/b2_native -p test_b2_job.py -v
```

| Suite | Passed | Failed | Skipped | Time |
|---|---:|---:|---:|---:|
| [Distribution wrapper](../../build/WI-20261212-ATS-028/final.log) | 1 | 0 | 0 | 19.434 s |
| [Same 20 child cases separately logged](../../build/WI-20261212-ATS-028/children.log) | 20 | 0 | 0 | 17.123 s |

Counts overlap. The wrapper compares two in-memory ZIPs, verifies all manifest digests, tests all 21 modules with forbidden execution arguments, extracts to a temporary directory and runs the test file with that directory as its sole argument using Python -I -S -B. The child logged ZIP SHA-256 4e85baae1a2bb4514bae14b449ce04f913b3986e8440e51611f5469004be472b. WI031 owns the final combined identity.

The [native entry case](../../build/WI-20261212-ATS-028/native-final.log) exercised main, daily_scope capture and preflight, real package pins, NativeBackend.capture, online.execute, DailyMonitor heartbeat, synthetic mailbox, scheduled and service ledgers and signed output. It rejects expired heartbeat. Unit properties have a separate positive and negative fixture. Subprocess launch and sockets are blocked inside the child, with explicit local substitutes for systemctl and a denied datagram. Linux metadata, supervisor, source observations, credentials, services, cgroup metrics, clock, DB and storage are simulated. The package CLI bootstrap is tested for rejection. The positive case enters main in the imported bundle and does not establish a privileged Linux launch.

Intermediate isolated failures are preserved in [review logs](../../build/WI-20261212-ATS-028/). The fixture initially shadowed a witness hash, left a systemctl file read unmapped on Windows (file absent), used a nonnumeric monitor deadline and later lacked lstat metadata for the synthetic supervisor. Corrected fixture boundaries passed before the wrapper rerun.

## Risks and rollback

Keep the candidate unarmed. Real systemd property spelling and timing, ownership and mount namespace, isolated Python dependencies, resource limits, actual denial, database and signed witness freshness, seven real windows, cost, provider behavior and restore require separate approval and evidence. No estimate is a billing cap. No previous arm, signer or historical claim can authorize these operations. Withhold this candidate on drift, preserve all original records and reconcile future ambiguous attempts before any further scheduling. No retry, unpin, claim deletion or pruning is performed. WI031 is the combined retest and packaging gate.
