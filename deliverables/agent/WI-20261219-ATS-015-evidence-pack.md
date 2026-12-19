# Evidence Pack: WI-20261219-ATS-015

## Summary

2026-12-19 KST, re on Windows, under REQ-20261219-ATS-007. Prepared a private systemd failure rehearsal for MA to run against disposable units.

## Scope / DoD Check

- [x] Verify policy rendering, reject drift, restrict fault injection to the newly created test services.
- [x] Prepare app and DB stand-ins with production dependency direction, real isolated nginx, exit 78 and persistent failure fixtures.
- [x] Record the MA-owned host results separately.

## Reference Documents

The WI015 handoff applies .claude/config/context-injection-rules.json for the re role.

| Tier | Inputs | Purpose |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope, quality, reporting |
| 1 | docs/policies/security-policy.md | Isolation |
| 2 | docs/index.md, REQ-20261219-ATS-007, WI-20261219-ATS-012 evidence, scripts/deployment/b2_evening_live/server_worker.py, build/WI-20261213-ATS-130/actions.py | Prior situation and preserved boundaries |

## Evidence Pointers

scripts/deployment/b2_recovery/rehearse.py renders five private units and policy drop-ins with generated names. Its process kill is limited to a pidfd after matching the unit fragment, cgroup, MainPID and invocation. The nginx fixture serves a literal response over a disposable Unix socket.

## Commands and Tests

Windows stdin harness with python -I -S -B - compiled the script, accepted one expected policy, rejected nine changed properties individually, and checked five generated units, the Unix listener and both literal policy bodies. The script expects MA to deliver reviewed source to a root Python process with the same flags on Linux.

## MA field diagnostics

The initial check stopped at DEPENDENT_STOPPED after standalone app recovery in 5.255 s and DB recovery in 5.254 s. It demanded an unchanged application invocation. The journal instead showed the service manager coordinating an application restart when restarting its required DB. Scratch cleanup succeeded.

The MA-owned DEPENDENCY trial on the VPS confirmed an active app under a new invocation after DB recovery in 5.253 s and again six seconds later. Application automatic retries remained zero and the effective restart prevention was 78. A deliberately stopped app remained inactive through a second DB recovery in 5.251 s. WI015_CLEAN and exit 0 were observed. The integrated check now requires a running application with verified ownership and policy, recording whether its invocation changed.

The next integrated attempt recovered the app, DB and nginx in 5.661, 5.256 and 5.260 s, respectively. The coordinated application restart, deliberate stop and exit 78 hold succeeded. RATE_exit-code stopped the check before a passing verdict. The supervisor's journal showed four starts and a blocked additional start while systemd retained exit-code. Cleanup succeeded. The revised check requires journal evidence of four starts and one blocked request, four restart attempts, failed state and zero MainPID twice six seconds apart.

The first focused RATE attempt observed only three Started events. Four Starting events and four status-1 exits had been observed in the isolated unit journal. A fast failure from /usr/bin/false could precede a Started event. The revised fixture delays exit by 250 ms and requires exactly four Starting events and four status-1 main process exits from PID 1 for its unique unit.

## Final MA field results

2026-12-19 at approximately 20:31 KST on the existing VPS. MA supplied reviewed source to isolated Python with MODE='RATE' and then in default RUN mode. Both used SHA-256 `0e907eb642c4d900e5a730d688f1fa9130836f43dd09b0ba0be4624a70b22a29`.

| Check | Observed |
|---|---|
| Policy identity | POLICIES_VERIFIED |
| Application process after SIGKILL | 5.262 s |
| DB process after SIGKILL | 5.263 s and dependent application active after coordinated restart |
| nginx master after SIGKILL | 5.666 s including private Unix socket HTTP check |
| Explicit application stop | Remained stopped after six seconds |
| Application exit 78 | Held with zero restarts |
| Rate gate in both runs | Two samples six seconds apart each showed four Starting events, four exit-1 events and one blocked attempt in 23 matching rows from PID 1, failed state, zero MainPID, four restart attempts and retained exit-code |
| Cleanup | WI015_CLEAN for both, integrated exit 0 |

Measured intervals cover the supervisor and synthetic fixtures. Application readiness and production recovery times cannot be inferred from these intervals. WI013 owns live policy application and status.

## Risks / Rollback

The isolated app and DB processes represent service lifecycles. Their checks do not cover database contents or DB reconnect behavior. The runner removes its own unit files and stops or resets only its unique services. The active site, real service units, credentials and evening schedule are outside the script. If cleanup fails, identify only matching scratch units and process ownership before intervening.
