# Evidence Pack: WI-20261213-ATS-009

2026-12-13 KST · se · REQ-20261213-ATS-003 · Windows, worktree from main 0d2299e · local only

## Scope and references

- [Handoff](WI-20261213-ATS-009-handoff.md), Tier 0 core principles, development, documentation, glossary in docs/standards. Tier 1 security policy. Tier 2 docs/index.md and [WI008](WI-20261213-ATS-008-evidence-pack.md), [WI007](WI-20261213-ATS-007-evidence-pack.md), WI047/03 host check, backup_runtime.py:115–145, backup_protocol.py:183 and full_restore_prep/native_ops.py:123–199. No frontend changes. Scoped test and create-wi-evidence-pack applied.
- [x] Added a host-only file phase owner behind control.supervise. No CLI or transport. [Source](../../scripts/deployment/backup/b2_field_host/owner.py) and [tests](../../scripts/deployment/backup/b2_field_host/test_owner.py).
- [x] Existing root 0600 single-link operations.lock, nonblocking lock, PID/device/inode continuity. Fresh single-use random identity, immutable trial naming, host admission, fenced creation of a private preallocated image. Format only the fresh private regular file before attaching. Validate loop, backing and mount before staging. Host supervisor retains WI008 time limits and original B1 identity sampling.
- [x] WI047 trusted() treats its last path as a regular file. WI008 populate() would hold on the mounted directory. The new owner validates its directory ancestry and mount directly and reuses layout(). Existing files and pins stay unchanged. Added RemainAfterExit=yes to the new dedicated worker only, retaining the expected invocation and exit for inspection before stop. Admission requires an empty worker cgroup on successful exit. Private synthetic restored bytes are checked against nine independent pins and copied to db-input with regular read-only files for a subsequent separate phase.
- [ ] No host wrapper launched. No Linux mount, systemd or service state tested. No network, private input, real restore, B1 change, schedule or Git mutation. WI010 is a separate workload. No DB or application unit starts here. The transient db-input copy is consumed only if a future integrated supervisor inserts a second bounded phase before recovery. The current file phase disposes of it in normal teardown.

## Tests and identities

From the repository root:

    python -I -B -S scripts/deployment/backup/b2_field_host/test_owner.py -v
    python -I -B -S scripts/deployment/backup/b2_field_host/test_host.py -v

Local results under build/WI-20261213-ATS-009. First log first.log preserves 15 setup errors in 18 tests because a blanket fstat test double masked the real reviewed source file. Restricted the double to the synthetic descriptor. Added retained exit coverage. second.log passed 19/19. wi008-regression.log passed 16/16. Actual synthetic WI007 ZIP bytes, inventory and duplicate/tampered handoff checks ran on Windows. Linux file modes, lock, mounts, process and command side effects are simulated or untested. These do not count as native rehearsal.

| File | SHA-256 |
|---|---|
| owner.py | E4F2A46757F03AD922CA8A20F536DB665CA89DD1A6FFD3943C8FC72760C38EFB |
| test_owner.py | 939372A64C21E09911710DB14D2873BBC767801A26D6728E53C956F6A3AE6F98 |
| second.log | 812773AC8930E736FC459152C4351B34373AA642C54D93462AD076B6A6D82FA4 |
| wi008-regression.log | B06AA3AC2470B1D84F771BB02D5741AAB691145F4592EC9A5587A72BED6E8E73 |

## Risks and rollback

Hold field activation. Require independent review, fixed trusted parent wrapper with dedicated hard timeout and local custody log, correct source hierarchy/hashes, host prerequisites, testing of daemon reload, drop-ins, effective namespace and cgroup behavior, and integration of separately reviewed WI010 roles before VPS acceptance. WI006's stage removes its transient proof, so a wrapper must keep the verified archive present throughout admission. The shared operations lock is held only in the attempted file rehearsal. This code does not authorize or run a backup. Successful stop precedes releasing any private unit, mount, loop attachment, image and mountpoint in reverse acquisition order. Pending transitions, lock or ownership drift and unresolved manager state hold instead of retrying cleanup. On crash the receipt is process-local. Inspect status before any retry. Withhold the candidate on discrepancy. No live rollback was needed.
