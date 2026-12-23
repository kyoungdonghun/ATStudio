# Evidence Pack: WI-20261223-ATS-018

## Summary

Docops reconciled the original ⑭–⑰ roadmap with the December 23, 2026 KST Windows reviews and MA's separate source checks.

## Scope / DoD Check

- [x] Link the approved request to dated results and remaining release decisions.
- [x] Correct the offline sales dependency description and preserve the separate build and provider gates.
- [x] Identify partial runs, independent verification and rollback limits.

## Reference Documents

Injected pointers from the [handoff](WI-20261223-ATS-018-handoff.md) under `.claude/config/context-injection-rules.json` for docops documentation work.

| Tier | Pointers | Use |
| --- | --- | --- |
| 0 | `docs/standards/` core-principles.md, development-standards.md, documentation-standards.md, glossary.md | Evidence, scope and terminology |
| 1 | `docs/policies/` security-policy.md and quality-gates.md, `docs/architecture/system-design.md` | Separation of duties and exclusions |
| 2 | [Decision entry](../../docs/index.md#current-decision-entry), [prior REQ](../user/REQ-20261220-ATS-031.md), [roadmap](../user/WI-20261220-ATS-121-summary.md), current REQ, WI010–017 summaries and NHN README | Original stages and current evidence. React references in the handoff are conditional, with no UI changes here. |

## Evidence Pointers

- [REQ status](../user/REQ-20261223-ATS-001.md), [summary and review links](../user/WI-20261223-ATS-018-summary.md), this pack and [sales trial prerequisites](../../scripts/nhn_mail/README.md#separate-sales-trial) are the documentation changes.
- [WI016](WI-20261223-ATS-016-evidence-pack.md) owns the dated backup comparison. Docops did not access the server or store. [WI017](WI-20261223-ATS-017-evidence-pack.md) covers 920 working-tree paths before that report pair. MA owns final Git checks.

## Commands and outputs

Docops used `git status -sb`, `git rev-parse HEAD`, `Get-Content -Encoding utf8` and `Select-String` to review local sources and reports on main at base `93a907c9adf8717fa0069bf7ed4865b1f6ad8fbf`. The working tree contained changes. The base commit alone does not identify the tested candidate. A Windows wildcard path failed in rg and was read using Select-String. Check relative Markdown targets from each changed file and verify the sales modules in `scripts/validation/sales_pc/`.

Docops checked all four UTF-8 documents with Python pathlib and a Markdown link pattern. All 34 relative file references resolved and no trailing whitespace was found. This check did not validate heading anchors.

## Tests

MA supplied the following separate results. Counts overlap across reviews. Use isolated source copies with local dependencies, LF overlays for release builds and generated data only.

| Source and check | Observed outcome |
| --- | --- |
| Frontend, `vitest run --maxWorkers=2`, `npm run typecheck`, `npx --no-install eslint src --no-color` under frontend | Vitest passed 2,308 tests in 149 files. TypeScript and ESLint passed. [WI012](WI-20261223-ATS-012-evidence-pack.md) records the focused regression tests. |
| Scoped JUnit copy, `-PsalesCandidate=true` | 380 passed of 381. One opt-in browser fixture skipped. |
| Separate scoped PC copy, `-PsalesRelease=true` | 146 passed of 147. One opt-in browser fixture skipped. |
| Independent PC and pricing builds | Both fresh JAR hashes matched their respective references. For build IDs, commands, pins and separate Chrome exercises see [WI010](WI-20261223-ATS-010-evidence-pack.md) and [WI014](WI-20261223-ATS-014-evidence-pack.md). |
| Sales isolation after [WI013](WI-20261223-ATS-013-evidence-pack.md) | 31/31 including MySQL. Preserve the historical helper and SQL line endings. |
| NHN offline suites | 111/111. Separate `python -B scripts/nhn_mail/trial_test.py` passed 10/10. All exchanges simulated. |
| Selected index archive, fresh temporary extraction | 48 watch and 10 restart tests passed using [WI015 patterns](WI-20261223-ATS-015-evidence-pack.md). Deployment passed 35 after restoring the tracked deploy directory omitted from the first temporary extraction. NHN trial passed 10. Restore control passed 6. The retained refund marker preclose case passed separately. |

Additional migration discovery in the temporary archive exceeded MA's 100-second wrapper timeout. That attempt is incomplete. Only its synthetic MySQL instance was gracefully shut down and discarded. [WI011](WI-20261223-ATS-011-evidence-pack.md) independently records 14 migration and 12 restore passes across module runs. Use that pack's dedicated commands for test_rehearse.py, test_preclose, test_sales_control_restore.py and test_sales_roundtrip.py with sufficient time for isolated MySQL startup and disposal.

MA then ran each module in a separate temporary archive tree containing only deploy, scripts, src, frontend and Gradle inputs, with a 1,200-second process timeout per run. `python -B -m unittest discover -s scripts/sales_migration -p test_rehearse.py` passed 6/6 in 222.766 seconds. `python -B -m unittest scripts.sales_migration.test_preclose` passed 8/8 in 217.400 seconds.

## Risks / Rollback

Withdraw only these two reports and restore the corresponding REQ progress block and README paragraph if superseded. Preserve older evidence and unrelated changes. For a failed rehearsal use the owning WI's recovery procedure. Preserve uncertain claims and receipts without replay or cleanup. No operational rollback, backup extension, live load, provider access, real migration or commercial release was authorized by this report.

## Follow-ups

See Git history for the committed selection. Historical references to operational packets may require local evidence. Preserve the originals. The [stage table](../user/WI-20261223-ATS-018-summary.md) lists the remaining decisions. A simulated receipt cannot establish external delivery or approval.
