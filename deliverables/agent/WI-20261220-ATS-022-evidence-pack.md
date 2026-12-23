# Evidence Pack WI-20261220-ATS-022

## Summary

On 2026-12-20 KST, re added complete file and closing-record comparisons to both local copy paths and verified them with six in-memory unit tests on Windows, shared `main` at `2076274` with existing changes.

## Scope and DoD

- [x] Demonstrate the gap with synthetic dictionaries and bytes.
- [x] Compare the complete second manifest with the first closed copy, pinned to the retained source set.
- [x] Pin the exact independent closing record and first closed head before the second restore. Check them before and after replay.
- [x] Verify success and refusal with pure Python comparisons. No temporary data or repository to dispose of.

The [WI021 reviewer](WI-20261220-ATS-021-handoff.md) identified a static concern that checks of selected files and accounts could miss unexpected files or a distinct closure reference on the second restore. Automatic tool security review then interrupted WI021. No runtime reproduction is attributed to WI021. WI022 used the narrower comparison and in-memory test scope in the approved [REQ](../user/REQ-20261220-ATS-007.md). The interrupted actions were not resumed.

## Reference documents

The [handoff](WI-20261220-ATS-022-handoff.md) lists the following input pointers. Assignee `re`, validation, required tiers `[0]` per `.claude/config/context-injection-rules.json` line 55.

| Tier | Handoff pointers | Purpose |
|---|---|---|
| 0 | `docs/standards/core-principles.md`, `development-standards.md`, `documentation-standards.md`, `glossary.md`, `evidence-pack-standard.md` | Scope, coding conventions and evidence |
| 1 | `docs/policies/security-policy.md`, `quality-gates.md`, `access-control-policy.md` | Local verification boundaries |
| 2 | `docs/index.md`, `docs/templates/eval-report-template.md`, `.agents/skills/react-best-practices/AGENTS.md` | Decision and reporting pointers. No UI work |
| Context | [WI018 evidence](WI-20261220-ATS-018-evidence-pack.md), [WI020 summary](../user/WI-20261219-ATS-020-summary.md) | Earlier rehearsal and context |

## Evidence pointers

- `scripts/validation/synthetic-full-restore/rehearse_b2_erasure.py` lines 66–76, 184–186 and 233–254. Pre-edit SHA-256 `BAE5AE0AA731C06BA73641D9B845880D82110D34217C5BF6352622752B9020B0` matches WI018. Updated SHA-256 `CA9F5E230C8B517AA3087D1FFBE7EFD99A34AE7F7BE072AA7E55068D39397888`.
- `scripts/validation/synthetic-full-restore/test_rehearse_b2_erasure.py` lines 16–48. SHA-256 `5E56AFFA227107A0F39FF728050B5EAFD4CD062C201A1C47BB69FFDA2BC1FD28`.
- `B2TrialErasureMysqlFixture.java` lines 360–373, 398–415 and 479–492 supply the existing replay and named-file checks. `b2_ledger_roundtrip.manifest` supplies relative paths and file hashes. Neither was changed.

## Commands and tests

The pre-edit model demonstrates two incomplete comparisons. It does not simulate Java validation of the record chain. The first shell invocation had a quoting syntax error. The corrected command below passed and showed that checking only named files or the last line leaves full-data differences undetected.

```powershell
python -B -c "old={'public/one':b'a','public/two':b'b','public/three':b'c'}; second=old|{'private/extra':b'x'}; head=b'f'*64; record=b'sample\nCLOSE '+head+b'\n'; changed=b'changed\nCLOSE '+head+b'\n'; assert all(second.get(path)==value for path,value in old.items()) and 'private/known' not in second and old!=second; assert changed.splitlines()[-1]==record.splitlines()[-1] and changed!=record; print('Model only: named-file and final-line equality both miss full-data differences')"
python -B scripts/validation/synthetic-full-restore/test_rehearse_b2_erasure.py -v
git diff --check -- scripts/validation/synthetic-full-restore/rehearse_b2_erasure.py
```

Six tests passed in 0.001 s. Equal data in a different listing order passed. Extra, missing, altered and renamed items, an oversized baseline, changed record bytes with the same head, invalid closing markers and absent or different final heads were rejected. The diff check passed.

## Separate MA integration verification

On 2026-12-20 KST, MA reported running the following commands in order on the same Windows checkout with the updated script SHA-256 above.

```powershell
python -B -u scripts/validation/synthetic-full-restore/rehearse_b2_erasure.py --restic
python -B -u scripts/validation/synthetic-full-restore/rehearse_b2_erasure.py
```

Both exited 0 with `PASS closed file manifest, independent record and final head` and `PASS local fixture disposed`. MA also confirmed successful cutover and repeat checks on both paths. The negative comparison cases above were tested in memory only.

## Risks and rollback

The expected count of three is specific to this synthetic fixture. The comparison checks exact bytes against a local observation and does not establish external custody or operational recovery. The re assignee made no Java changes and ran no integration commands. No real accounts, external services or existing backup data were used. No blocked successor.

To revert only WI022, remove the new test module and undo the comparison helpers, manifest and record captures and checks, restoring the original local imports and WI018 withdrawal comparison. Preserve other working-tree changes and the historical evidence.
