# Evidence Pack: WI-20261219-ATS-016

## Summary

2026-12-19 KST. The re agent prepared an isolated Java and MySQL systemd rehearsal on Windows under REQ-20261219-ATS-007. The MA owns host execution.

## Scope / DoD Check

- [x] Verify source pins, policy parity, compilation of the outer runner and generated launch helpers.
- [x] Restrict fault injection to the test units via cgroup, invocation and PID file descriptors.
- [x] Record MA host readiness and data checks.
- [x] Confirm scratch cleanup separately.

## Reference Documents

The WI016 handoff applies .claude/config/context-injection-rules.json to the re role.

| Tier | Inputs | Purpose |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope and verification |
| 1 | docs/policies/security-policy.md | Isolation |
| 2 | docs/index.md, REQ-20261219-ATS-007, WI-20261219-ATS-012 evidence | Recovery boundary |
| 2 | build/WI-20261219-ATS-010/host.py, build/WI-20261219-ATS-011/dbapp.py, scripts/deployment/b2_recovery/rehearse.py | Pinned staging, synthetic database and service behavior |

## Evidence Pointers

The temporary rehearsal script in build/WI-20261219-ATS-016/full.py receives HOST and DBAPP source strings through the MA's reviewed stdin transport. The two systemd units use the current JAR, disposable database and loopback-only network with no credentials from production. The application helper and database launcher replace their Python processes with Java and mysqld. A helper in the same private namespace checks API response, database and file state on each start.

## Commands and Tests

The local Windows harness used python -I -B -S - with a stub pwd module and simulated namespace inode. The two inputs rejected independent one-character changes. The generated script compiled, contained one execve per target, and both policy bodies matched the WI013 policies byte-for-byte.

## MA field trial

On 2026-12-19 at about 20:32 KST the MA executed the isolated drill on the VPS using full.py SHA-256 52e64b043dae460f5338de7519b7cf8a994146e39065709370e72cf2e23bb249. All three stages reported CENSUS_MEDIA_API_RANGE_OK and the runner reached WI016_PASS.

| Milestone | Elapsed seconds |
|---|---:|
| Initial synthetic setup and readiness | 33.089 |
| App termination to verified readiness | 25.079 |
| DB termination to DB and application readiness | 30.346 |

Checks covered 52 tables, six plans, one synthetic administrator and READY track, unchanged synthetic WAV and MP3 hashes, the catalog and three exact HTTP 206 byte ranges. A changed application invocation was required after both forced exits, with the DB invocation unchanged after the independent app crash and changed after DB failure.

The first outer run ended with CLEAN_UNITS. The manually stopped Java process reported status 143 and systemd retained a failed state. The DB was inactive. The corrected scratch cleanup routine accepts this status only after an explicit stop when no job or process remains. Five targeted simulation checks passed, including the rejected DB status 143 and active-job cases. The MA confirmed WI016_CLEAN and zero remaining scratch units and files after a dedicated cleanup bound to these particular inactive resources.

The second run used full.py SHA-256 66923895d685466de6cd1b4dfa78f3b31cbe787b789fdc1e1d6241c8c42123b9. Initial readiness took 35.034 seconds and app recovery took 25.767 seconds. During the DB test the checker interrupted the application startup 39 milliseconds after the earlier invocation stopped with status 143. This attempt did not establish DB recovery. Cleanup reported CLEAN_UNITS again, with both units inactive on inspection.

The revised full.py SHA-256 is 4aada9935497d2dbaf31d8aa98049c1d01fd05733a5f370f0efbd6d90bf94b76. It waits through the app's intermediate 143 status on coordinated recovery and pending jobs. Readiness requires a new app invocation with no pending job, the original data and API assertions, and the same timeout. Cleanup stops each scratch unit in sequence, waits for zero tasks and jobs, and records the initial exception even if cleanup also fails. Five pending-state and six cleanup checks passed locally. The policy and crash sequence did not change.

## Final MA field result

The MA confirmed the second dedicated cleanup succeeded after checking the exact identities and inactivity of its two scratch services. The third run used the revised 4aada993 script on 2026-12-19 from 20:37 to 20:39 KST. Each checkpoint returned CENSUS_MEDIA_API_RANGE_OK.

| Milestone | Elapsed seconds |
|---|---:|
| Initial setup and readiness | 33.728 |
| App automatic recovery | 25.084 |
| Coordinated DB and app automatic recovery | 31.658 |

The third run recorded WI016_PASS, WI016_CLEAN and process exit 0. Independent inspection by the MA found no remaining scratch directories, units or files. Measurements include all readiness checks in this resource-limited synthetic environment.

## Risks / Rollback

Cleanup stops the two named temporary services, verifies their state and file identities, then removes the isolated directory. If cleanup fails, reconcile only the matching generated units and directory. The rehearsal cannot establish behavior for in-flight production transactions, hardware loss or workload-dependent recovery time.
