# Evidence Pack for WI-20261213-ATS-013

2026-12-13 KST, Windows, main 0d2299e plus uncommitted work. [Handoff](WI-20261213-ATS-013-handoff.md) · [Scope](../user/REQ-20261213-ATS-003.md) · [Summary](../user/WI-20261213-ATS-013-summary.md)

## Scope and inputs

Independent CR review of WI009–011. Input pointers follow the handoff and .claude/config/context-injection-rules.json. Tier 0 core principles, development and documentation standards and glossary. Tier 1 security and quality policies. Tier 2 docs/index.md, WI007–011 packs, WI045 final worker, WI047/03 checker, WI008 owner contract and WI007 synthetic ZIP.

- Reproduced a worker stop when the current invocation had not been identified. The host checks an idle worker before starting, stops only after matching its recorded invocation and requires an idle unit with no job or populated cgroup if never started.
- A disposable MySQL update to tracks.bpm kept counts unchanged and passed the old census. Added a fixed SHA-256 for the sorted populated tables with all columns, deterministic ordering and UTC client sessions. The eight rows are bound to the pinned WI007 archive only. A different seed needs a newly reviewed pin.
- A mock worker proceeded without boto3. The adapter now imports required provider symbols before dispatch, with no client creation. The launcher still has to authenticate the interpreter and dependency path before import. No site-directory fallback was added.

## Evidence and repeatability

Local records under [WI013](../../build/WI-20261213-ATS-013/). See adapter-before.log, owner-before.log and drift-before.log for negative baselines. Run in the project root with the existing WI007 and WI010 fixtures. The regression files use their original temporary roots and clean their own scratch. Review logs and the isolated reproduction are under WI013.

    python -I -B -S scripts/deployment/backup/b1_transition/test_adapter.py
    python -I -B -S scripts/deployment/backup/b2_field_host/test_owner.py
    python -I -B -S scripts/deployment/backup/b2_field_host/test_host.py
    python -I -B -S scripts/deployment/backup/b2_field_db/test_db.py
    python -I -B -S scripts/deployment/backup/b1_transition/preflight.py
    python -I -B -S build/WI-20261213-ATS-013/drift.py
    python -I -B -S -c "import sys; from pathlib import Path; sys.path.insert(0, str(Path('scripts/deployment/backup/b2_field_db').resolve())); import replay as r; r.OUT=r.ROOT/'build/WI-20261213-ATS-013'; r.run()"

adapter.log 18, owner.log 20, host.log 16, db-final.log 11. All 65 passed. preflight.log verified 22 members and retained NATIVE_HOLD. drift-after.log confirmed changed row rejection and cleanup. replay.log used a copy of WI010 FixtureSockets.class verified by replay.py. Fresh 52 tables / 8 rows, JAR HTTP 200, three 206 ranges, 416 and nine denials, unchanged hashes for nine inputs and workspace removed. No provider or system service invocation.

| Path below scripts/deployment/backup | SHA-256 |
|---|---|
| b1_transition/adapter.py | 585B5C2D774A6FFD38CE3FAE4A2E75A68FE98CB244034F804C366D5A3A3A56F4 |
| b1_transition/test_adapter.py | A7826AF185FF0A492DEBA97991B2563AF5EF938201D00AD20F4EDEE9E0EE7D8E |
| b2_field_db/db_smoke.py | 27B801DA392F0260323EC9B05E0D30796C301985BF30167DDB993D830E9D064E |
| b2_field_db/test_db.py | 2B38B443018918333829C244B910C8C6AC60421FE382CFC775C6ED725A23A715 |
| b2_field_host/owner.py | F216CB7378C52A18AA145D6DBFA930289555B73C8194C4C9684ABB889861C1D8 |
| b2_field_host/test_owner.py | 2179AD67EF3E54E0DAF8C221AC725054842C62C3A25CE21CB4A65DC6EA013F78 |

## Limits and rollback

Keep field activation on hold. The native lifecycle, service dependencies, cache descriptor, resource ceilings, inherited unit restrictions, controlled SDK imports, installed artifacts and host continuity require separate validation. Verify the paired DB and JAR units and WI047/03 transient archive lifetime before admission. Do not use an unclaimed invocation as cleanup authority. External state is untouched. Withhold this candidate on drift, retain prior evidence and identify any partial work before a new attempt.
