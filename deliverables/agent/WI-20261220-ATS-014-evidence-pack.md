---
version: 1.0
last_updated: 2026-12-20
project: ATS
owner: cr
category: evidence-pack
status: stable
related_wi: WI-20261220-ATS-014
---

# WI-20261220-ATS-014 file erasure review

## Summary and scope

Windows, 2026-12-20 KST, cr, shared main 2076274 plus local edits. [REQ](../user/REQ-20261220-ATS-005.md) stage 8. Hold unresolved file mutations and unavailable shared files before declaring erasure complete.

- [x] Trace generated keys, retained references and journal ownership. Reproduce and repair unsafe progress in B2TrialFiles.
- [x] Verify key ownership, retry and shared bytes with isolated local files and H2. WI012 owns MySQL rehearsal.

## Reference documents

The [handoff](WI-20261220-ATS-014-handoff.md) carries the full paths under .claude/config/context-injection-rules.json for cr review.

| Tier | Pointers | Use |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary,evidence-pack-standard}.md | Scope, tests, traceability |
| 1 | docs/policies/{security-policy,quality-gates,access-control-policy}.md | Isolation and reporting |
| 2 | docs/index.md, docs/templates/eval-report-template.md, WI-20261219-ATS-019/020 and WI-20261220-ATS-010/011 evidence | Ownership, exit and hold checks. UI and related WI pointers in the handoff were outside this file-only change. |

## Evidence pointers

- src/main/java/com/atstudio/atstudio/service/B2TrialFiles.java, collect and drainOwned. StorageMutationRecoveryService.recover chooses a replacement copy using current references. Losing a reference first can change that choice. Check both old and new keys within the same storage root before removing references and again under the queue lock. Any state other than DONE holds the item. Preserve the journal.
- B2TrialFiles.retained verifies a surviving reference resolves through LocalStorageService.exists. Missing shared media blocks enqueue within the owner's erasure transaction or leaves an existing queue row pending. StorageDeleteResult.NOT_FOUND remains successful for unreferenced files.
- src/test/java/com/atstudio/atstudio/service/B2TrialFilesTest.java exercises temporary disjoint roots, generated keys, an owner mismatch, album, pending audio, notice and certification references, RETRY, FAILED, PREPARED and DONE, plus a 65-item queue crossing a page boundary. See [summary](../user/WI-20261220-ATS-014-summary.md).

## Commands and test results

Use a fresh ignored build/WI-20261220-ATS-014 directory. Its isolated.gradle contains `allprojects { layout.buildDirectory.set(layout.projectDirectory.dir('build/WI-20261220-ATS-014/out')) }`.

```powershell
./gradlew.bat --offline --no-configuration-cache --project-cache-dir build/WI-20261220-ATS-014/cache -I build/WI-20261220-ATS-014/isolated.gradle -Pb2Test=true test --tests '*B2TrialFilesTest' --tests '*B2TrialErasureGuardTest.fileQueueCannotAddressCatalogOrOtherNamespaces' --tests '*B2TrialErasureGuardTest.duplicatePathsDoNotBypassTheRawRowLimit'
```

1. Before correction the initial four B2TrialFilesTest methods failed three assertions. Collection accepted unresolved replacement. Drain reported success with a failed mutation or a missing shared file. See build/WI-20261220-ATS-014/before.xml.
2. Interim run with all B2TrialErasureGuardTest methods passed 4/4 file tests and 5/11 guard tests. Six concurrent WI013 registry and schema cases failed during development. Reported to WI013 and MA. See combined-TEST-*.xml in the same directory.
3. Final scoped command above passed 5/5 new tests and 2/2 original file guards at 00:58 KST, zero skips or errors, under out/test-results/test. Scoped git diff --check passed.

## Risks and rollback

Storage existence alone cannot prove unchanged content. Independent protected inventories, a write freeze, journal reconciliation and MySQL validation remain necessary. Per-key locking costs and concurrent changes were not measured. No existing database, backup, provider, deployment or Git write. Undo only these changes in B2TrialFiles, the new test and the two reports. Never clear pending work as a rollback.
