# WI-20261213-ATS-077 · Original Java process stop reconciliation

2026-12-13 KST · se · [Handoff](WI-20261213-ATS-077-handoff.md) · [REQ006](../user/REQ-20261213-ATS-006.md) · [Summary](../user/WI-20261213-ATS-077-summary.md)

## Summary and acceptance

MA reported a deliberate B1 Java stop with systemd reporting exit code 143, state failed, and no active PID. The prior controller correctly rejected failed units but lacked a specific reconciliation path. MA restored the original B1 instance before admission. This WI concerns local software and synthetic tests only.

- [x] Limit reconciliation to a successful explicit stop of the guarded original B1 application. Preserve the original fence bytes for the previous attempt's archive.
- [x] Require original process and invocation, a numeric exit of 143 within the stop's monotonic time window, no residual process, no listener and no occupied cgroup. Require a second matching systemd snapshot before changing only the original app's failure marker.
- [x] Verify actual inactivity after reset, reject changed service invocation and cross-snapshot races, preserve the independent B1 database and operator mail.
- [x] Rebind restored B1 app and nginx references supplied by MA, recheck the whole active set at the end of preparation, and pin the updated modules at the receiver and PC. Notify WI076 and WI078.

## Injected references

The SE handoff identifies `.claude/config/context-injection-rules.json` and the following context.

| Tier | Inputs | Purpose |
|---|---|---|
| 0 | `docs/standards/{core-principles,documentation-standards,development-standards,glossary}.md` | Scope, engineering, language, traceability |
| 1 | `docs/policies/{security-policy,quality-gates,access-control-policy}.md` | Limits, attribution, negative tests |
| 2 | `AGENTS.md`, injection rules, `docs/index.md`, `.agents/skills/react-best-practices/AGENTS.md`, ADR-20261212-001, 2026-12-13 REQs 003–006, WI029/032/033/038 and WI067/073/074/075 | Release boundaries, Linux status, caller contract |

## Evidence and exact pins

| Path under scripts/deployment/b2_cutover_host/ | SHA-256 |
|---|---|
| [services.py](../../scripts/deployment/b2_cutover_host/services.py) | 7c52c1067c7de2d624b4837a2cf43a0d7157ea54ff715ee52df24068950268ba |
| [services_linux.py](../../scripts/deployment/b2_cutover_host/services_linux.py) | ae9bf00e75b7f9b1482b2e4db12c3442e3ea4dc9d99d4e18d70c11df5b9cd170 |
| [services_test.py](../../scripts/deployment/b2_cutover_host/services_test.py) | 1434403a28319eb52646a0848ae2d131ef6e6890a1e35614c7eec03ff27da9b6 |
| [field_host.py](../../scripts/deployment/b2_cutover_host/field_host.py) | f885b016bfb37b6575c4bf6c3122ca102ab1be4e1b332b2ff8d566c3f40a8ca1 |
| [field_receiver.py](../../scripts/deployment/b2_cutover_host/field_receiver.py) | a5034b2ac740011bca20dda861c0cdf1fc1a564e33d6fc2cd36a4dd33d923b9c |
| [field_pc.py](../../scripts/deployment/b2_cutover_host/field_pc.py) | ab44820b7abfa500aaef35713d044905bff62e5a01686bf05a63cef5b420ac60 |

The root owner supplies current B1 invocation digests. The three guards retain WI067 FENCE. The original application fragment must still match OLD_UNIT. The old trial mail unit alone retains its disabled, failed, unoccupied exception. The ordinary idle test rejects every other failed unit. The new path uses the failed invocation and main-process evidence pattern in `scripts/deployment/backup/outer_recovery.py` ended_pilot_unit. The failure marker can be reconciled exactly once for the stopped service. It cannot start a unit or accept a failed stop command. Only the normal inactive/dead state can proceed. After stop and quarantine, the previous invocation is discarded for that unit. A successful start binds its new identity.

## Reproduction and results

Run from the checkout with WI046 artifacts and WI074 synthetic fixtures in place.

~~~powershell
python -B -I -S build/WI-20261213-ATS-077/tests.py
python -B -I -S scripts/deployment/b2_cutover_host/services_test.py
python -B -I -S scripts/deployment/b2_cutover_host/test_cutover.py
python -B -I -S scripts/deployment/b2_cutover_host/test_field_host.py
python -B -I -S build/WI-20261213-ATS-074/tests.py
~~~

Local Windows synthetic test groups passed 13 + 9 + 15 + 14 + 14 = 65. Logs in `build/WI-20261213-ATS-077/` are stop.log, services_test.log, test_cutover.log, test_field_host.log and tests.log, respectively. The new local fixture digest is ff611fb822b145436e65046e0c662d092d09bbfd9135e26c0ac2e097d1e454da. The model verified absent and empty retained cgroups. Wrong PID, invocation, status, result, timing, owner or fence, residual process, cgroup members, bound ports, nonzero command return, incomplete reset, same-PID nginx replacement, and mid-observation drift all held. The WI074 suite exercised the exact updated wire and staged import in fresh processes. No service or fixture process remained.

## Risks and rollback

The prior failed unit's full exit evidence is unavailable after the MA recovery. This local result does not prove what that old unit would have returned for each property. Missing evidence, an intervening restart or a nonzero systemctl exit blocks the transition. Stop and examine live unit state and journal before any new attempt. Preserve prior archived claims and do not re-enable B1 after uncertain admission. No SE remote connection, real credentials, real service operation, release replacement or user record changes occurred. WI078 owns independent review and MA alone owns any host action.
