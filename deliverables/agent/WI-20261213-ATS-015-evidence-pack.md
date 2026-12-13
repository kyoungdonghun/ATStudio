# WI-20261213-ATS-015 · Host integration

2026-12-13 KST · se · Windows · main 0d2299e with existing changes

## Scope and references

- [x] [Host glue](../../scripts/deployment/backup/b2_field_host/phases.py) uses WI009 owner and WI008 file supervisor, then WI010's distinct synthetic database and JVM roles. SQL and public/private audio inputs are isolated. Role mounts map the fresh ext4 image. A new one-use fixture credential is confined to the image. No public proxy, enrollment or daemon scheduling.
- [x] [Scoped tests](../../scripts/deployment/backup/b2_field_host/test_phases.py) check fixed payloads, confinement, admission, readiness, failure and recovery using test doubles.
- [ ] Native launch and independent review are pending. No remote commands, Linux privileged operations, installation, production changes, access grant, provider actions, Git writes or new expenditure.

[WI015 handoff](WI-20261213-ATS-015-handoff.md) and [REQ003](../user/REQ-20261213-ATS-003.md) via context-injection-rules.json. Tier 0 core principles, development, documentation and glossary. Tier 1 security and quality. Tier 2 docs/index, December 12 WI047/03, December 13 WI006–010 and WI013 peer corrections, full_restore_prep and b2_field_host plus handoff references.

## Evidence

- phases.py SHA-256 8CF3E31906D8374B8BBA3939EBAADFA492A9F0799A0CC02E30DDC9D489AD7816
- test_phases.py SHA-256 880113B8CF792B1C3DA03E0735766EE78C8E4D0199347C2EA53EE6F28B0F8115
- Tested against WI013 corrections. db_smoke.py 27B801DA392F0260323EC9B05E0D30796C301985BF30167DDB993D830E9D064E, owner.py F216CB7378C52A18AA145D6DBFA930289555B73C8194C4C9684ABB889861C1D8. Guard class FF3823F7B4493F95BE4064FC62C91DC56413917F90D809FA3EAC6C13C838EADD.
- python -I -B -S scripts/deployment/backup/b2_field_host/test_phases.py initially 10 passed and 3 errors because the test owner returned a mock instead of a cgroup path segment. Rerun after fixture-only correction passed 13/13. The tests never invoke real service control or signal a PID.

## Native admission and recovery

supervise_locked needs independently reviewed SHA-256 values for the four exact executables in EXES. No default pins or launcher are provided. Confirm root-owned runtime tree, package dependencies, compatible private mounts, available memory, loop ownership, AppArmor, syscall policy, absence of unit collisions and WI047/03 checks on the target. Supply the pinned source bundle and ignored build inputs via protected custody. Keep WI009 time and lock requirements. No conclusion about actual systemd acceptance, allocated UIDs, sandbox isolation, timing, service continuity, real data recovery or cleanup follows from mocks.

Verify file process success, cgroup emptiness, handoff inventory, DB readiness and exact loopback listener, shared private loopback only, app success, PID-bound DB final census, exact output and exit. Stop app before DB, require empty groups and owned files before releasing units, then invoke WI009 resource recovery. Lost identity or uncertain stage/cleanup holds parent recovery. Reconcile manually under exclusive control before any retry. No operational rollback was needed.
