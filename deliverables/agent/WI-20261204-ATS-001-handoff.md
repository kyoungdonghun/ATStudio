# WI-20261204-ATS-001 · Daily pilot backup and independent monitoring

REQ-20261203-ATS-002, following the verified WI010 capture. User directed the team to proceed with the finite seven-night KST pilot. MA coordinates, SE sales_stack owns the normal scheduler/executor integration, RE sales_browser owns the independent Windows monitor, ops sales_bridge owns native installation and verification. Preserve the other teams' file boundaries.

## Context and acceptance

Tier 0: docs/standards/core-principles.md, development-standards.md, documentation-standards.md and glossary.md in the same directory. Tier 1: docs/policies/security-policy.md. Tier 2: approved REQ, WI008/009/010 native evidence and summaries, ONLINE-SCHEDULE.md, LIVE-SERVICE.md, existing online monitor, dispatch, operator mail and retained backup sources. Verify each change against active source/host and preserve existing unrelated work.

Implement and test a finite sequence of seven nightly 03:00 Asia/Seoul opportunities (maximum seven actual attempts), new date-bound source observation and signed completion per day, timestamp/retry/overlap/expiry protection, current pilot app and DB availability, twelve decimal GB maximum per backup and the existing 30-minute window. Use the existing private storage; no pruning, site restart, paid monitoring host, standing ptrace, credential exposure, broad public endpoints or artificial time acceleration in production. Accurately handle missing/invalid/duplicate status, Windows sleep/power loss and recovery with a bounded actual operator alarm to the agreed address. Reuse the existing tested owner, transfer and verified release paths. Separate failed-state handling from healthy receipt issuance. Keep sales cutover and full on-site restoration out of the daily deployment; identify options for a genuinely isolated restore without moving live data off the VPS unapproved.

## Deliverables

Focused implementation and regression tests, actual native installed/armed status and first scheduled receipt only if observed, local Windows task state and alert result, seven-night results as observed and a safe disable procedure. Agent evidence and user summary must distinguish local fixtures, armed schedules, real timed executions and full restore. Ask for direct authentication only when necessary; do not install unrestricted access. Report any independent consent boundary before crossing it.
