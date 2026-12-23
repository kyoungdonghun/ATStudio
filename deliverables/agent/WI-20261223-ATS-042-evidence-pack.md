# Evidence Pack for WI-20261223-ATS-042

## Summary and acceptance

QA independently checked the Windows workspace on December 23, 2026 KST after [WI041](WI-20261223-ATS-041-evidence-pack.md). [User report](../user/WI-20261223-ATS-042-summary.md)

- [x] Reconcile the deletion set, retained files and pinned dependencies.
- [x] Exercise three synthetic continuation suites and rebuild offline in isolation.
- [x] Check the public and local documentation entry points and distinguish existing findings.

## Reference documents

The [handoff](WI-20261223-ATS-042-handoff.md) applies `.claude/config/context-injection-rules.json` to QA testing, required tier 0.

| Tier | Inputs | Purpose |
| --- | --- | --- |
| 0 | Core principles, development standards, documentation standards and glossary under `docs/standards` | Scope, code and reporting |
| 1 | Security policy, quality gates and system design | Protected inputs and review |
| 2 | [Entry](../../docs/index.md#current-decision-entry), [checkpoint](../../docs/registry/git-checkpoint-20261117.md), [WI032](../user/WI-20261223-ATS-032-summary.md), [request](../user/REQ-20261223-ATS-005.md) | Operating limits and local scope |
| 2 | [WI036](WI-20261223-ATS-036-evidence-pack.md), [WI038](WI-20261223-ATS-038-evidence-pack.md), [WI039](WI-20261223-ATS-039-evidence-pack.md), [WI040](WI-20261223-ATS-040-evidence-pack.md), WI041 above | Build identity, candidates, documentation and retained files |

React guidance was conditional. QA changed only this pack, its user report and the local progress section of the request.

## Evidence and commands

Primary checkout on `main` at `72416b747527149bb4144a86803f651df5c8f447`. Local audit inputs are ignored. Use these read-only commands only against the matching checkpoint.

```powershell
Get-FileHash build/cleanup1223/w40/allow.jsonl,build/cleanup1223/w40/before.jsonl
python -I -S -B build/cleanup1223/w40/pins.py
python -I -S -B build/cleanup1223/w40/state.py after
python -I -S -B scripts/deployment/b2_evening_live/test_continue_server.py
python -I -S -B scripts/deployment/b2_evening_live/test_continue_pc.py
python -I -S -B scripts/deployment/b2_evening_live/test_continue_route.py
```

Both manifest hashes matched WI041. Subtracting 73,573 approved files totaling 1,568,749,252 logical bytes from the baseline left 90,870 build files totaling 5,286,344,433 bytes outside the audit folder. The scan found zero unexpected removals, additions or changes. It checked path, size and modification time, also comparing SHA-256 for 343 build files. The 122 uploads, zero private uploads and 119 outputs received metadata checks only. PC entry, monitor, 13 dependencies, alert JAR, four NHN JARs, both kits, sales and operator artifacts, B2 application and two rollback scripts matched their pins. Synthetic server, PC and route cases passed 9, 8 and 13 respectively.

## Isolated build

QA reused the WI036 checkout with existing caches and node_modules. `git --no-optional-locks status --porcelain` was empty before and after. `git rev-parse "HEAD^{tree}"` returned `999357fe4c8626325875a66c79f1c9e139b3bcd6`. QA compared `git ls-tree HEAD src frontend build.gradle scripts/deployment/b2_evening_live` across both checkouts. All four object IDs matched. The MA checked the remaining documentation and Git attributes differences. This was a rebuild of matching sources in a previously used checkout.

```powershell
.\gradlew.bat --offline --no-daemon --max-workers=2 -Pb2Test=true compileJava compileTestJava bootJar -x test --rerun-tasks
Set-Location frontend
$env:npm_config_offline='true'
$env:npm_config_update_notifier='false'
npm.cmd run build
```

The optional home JDK directory probe found no directory. System Java 17.0.12 was available. Gradle ran all five tasks in 47 seconds. Test compilation reported deprecated API use in `AppConfigMultipartBoundaryTest.java` and unchecked operations. The B2 JAR SHA-256 matched WI036 at `651e6003d6f5d05cdf399a2e0d32e3880dcb1e1542fb01c78aa237531c6e8600`. ZIP inspection found one B2 marker and no sales marker. TypeScript and Vite exited 0 in 19.44 seconds combined and produced `dist/index.html`. No JUnit, frontend test suite or browser exercise ran.

## Documentation checks

QA matched the two index hashes in WI039. Resolve inline Markdown links and dependency paths from their logical document directories. Compare public paths with `git ls-tree -r --name-only 72416b7` plus the selected new files and use the public index overlay. Compare local paths with the working tree. Check fragments against headings or explicit anchors. The first pass treated 15 line references as headings. Checking those line numbers against target file lengths resolved all 15. README passed 14 references, the operations guide 22, the public index 390 and the working index 667. No external links were fetched. Final publication selection belongs to the MA.

The MA reported 9,184 unchanged validator findings before and after cleanup. These comprise 9,177 under build, two retained script snapshot links, three archived links to two already absent artifacts and two PowerShell prompt false positives. None targeted the removals. The orphan count fell from four to zero.

## Risks and rollback

Logical bytes do not measure free disk space. Rebuild generated files in isolation and recover identical duplicates from the three retained peers after verifying hashes. Reproducing the eleven older binaries exactly remains unverified. Git cannot restore ignored outputs. Reverse only the three QA document edits to withdraw this report. QA made no Git writes, provider calls, service or schedule changes, mail submissions, payments, database accesses or operational backup and restore attempts. Existing restrictions remain in effect.
