# Evidence Pack · WI-20261225-ATS-026

## Summary

The independent PC15 disposition review reproduced premature removal and incorrect completion in disposable Windows fixtures. Both paths now check the remaining records after database removal and before completion.

## Scope / DoD check

- [x] Reproduce the failures and report them to MA before changing the disposition code.
- [x] Require the original comparison bytes across separate confirmation. Hold an unknown receipt with the two-unit claim intact.
- [x] Exercise both the direct trial and the earlier ledger route. Keep external actions closed.

## Reference documents

The [WI026 handoff](WI-20261225-ATS-026-handoff.md) assigns local retention and confirmation review to pg under `.claude/config/context-injection-rules.json`.

| Tier | Injected context | Purpose |
| --- | --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Change scope, verification and terminology |
| 1 | docs/policies/{security-policy,quality-gates}.md | Protected evidence and failure handling |
| 2 | docs/current-operations.md, [REQ009](../user/REQ-20261225-ATS-009.md), [WI023](WI-20261225-ATS-023-evidence-pack.md) | Trial restrictions and previous disposition results |
| 2 | [Local checks](../../scripts/nhn_mail/PC-LAUNCHER.md#local-checks), scripts/nhn_mail/{pc_disposition,test_pc_disposition}.py | Reproduction on disposable local data |

## Evidence pointers

- Before correction, changing the comparison, match or progress marker immediately after database removal allowed completion. Changing the last mail result left only one of nine mail files. On the earlier route, disagreement in the second protected copy could lose the first.
- [pc_disposition.py](../../scripts/nhn_mail/pc_disposition.py) lines 77–103 reuse the full mail comparison. Lines 139–166 bind the protected comparison bytes across confirmation and check the expected files, consumption, progress, quota and match. Lines 168–191 recheck all mail and both applicable copies before the first remaining removal, repeat individual checks, then recheck state before retiring the comparison and marking completion.
- [test_pc_disposition.py](../../scripts/nhn_mail/test_pc_disposition.py) lines 99–121 assert retained records. Lines 197–225 cover a resealed comparison and an unknown receipt. Lines 234–281 exercise interruptions through summary creation. Lines 300–304 cover the earlier route.

## Commands and outputs

2026-12-25 KST, pg, Windows, Python 3.14.3. The shared working tree on main at `7d43950e674e2e102cf665109a9c1bd790fe47d3` already contained WI023 changes. Final working bytes measured with `Get-FileHash -Algorithm SHA256` follow.

| File under scripts/nhn_mail | SHA-256 |
| --- | --- |
| pc_disposition.py | `0277056000bcb9410a528e865e7308f4d1edcc1457aafd15e8b0be5b3ceb0149` |
| test_pc_disposition.py | `542ecd69c29013bfafb738a36fda6e2eb3c7bc453785b40a69940e4eced70554` |

`git diff --check -- scripts/nhn_mail/pc_disposition.py scripts/nhn_mail/test_pc_disposition.py` passed.

## Tests

From the repository root with integration opt-in off, run the following commands.

~~~powershell
python -I -S -B scripts/nhn_mail/test_pc_disposition.py -v -k after_database_removal -k during_mail_removal -k interruption_at_summary
python -I -S -B scripts/nhn_mail/test_pc_disposition.py -v
~~~

The focused set failed 8 of 8 before correction and passed 8 of 8 after correction. The complete suite passed **35 distinct cases** in 7.238 seconds with zero skips. It includes the eight focused cases, two additional tests and 25 previous cases. Fifteen cover direct disposition and twenty cover the earlier route.

## Risks / rollback

- [pc_database.py](../../scripts/validation/sales_pc/pc_database.py) lines 223–244 start irreversible file removal at `shutil.rmtree`. A failure can leave a partial database. The checks do not make multi-file removal atomic.
- A disagreement detected immediately after database removal preserves the remaining nine mail files, comparison and match, progress, lock, consumption and the original claim or ledger. Both earlier-route copies remain at that point. An interruption during mail removal can preserve only the files still present. After summary creation the anonymous summary can remain alongside progress, consumption, lock and the original claim or ledger. Only the final rename produces `complete`. Never resume an interrupted disposition or recreate a claim.
- To withdraw this change, keep both paths closed and revert only WI026 changes to the paired Python files. Preserve the WI023 edits and all retained trial records. A code rollback cannot restore removed data.
- Synthetic temporary trees used Windows CurrentUser protection with mocked ownership checks. No real trial data, review pin, provider, payment, port, Chrome, MySQL server or Git write was involved. Filesystem erasure, backup recovery, provider outcomes and production behavior remain outside this check.

## Follow-up

WI027 owns integrated rehearsal and the user summary under REQ009. The frozen files were reported to MA for that run.
