# Evidence Pack: WI-20261223-ATS-039

## Summary

DocOps separated the B2 operating decisions from earlier trial records and
verified separate local and public indexes on Windows on December 23, 2026 KST.

## Scope and completion

- [x] Link current decisions, pending approvals and proposals from both entry points.
- [x] Preserve historical observations, original headings and local-only records.
- [x] Check the public candidate against the tracked tree and the local index against local paths.

## Reference documents

The [handoff](WI-20261223-ATS-039-handoff.md) assigns documentation to DocOps
under the [approved cleanup](../user/REQ-20261223-ATS-005.md). Context follows
`.claude/config/context-injection-rules.json`.

| Tier | Inputs | Use |
| --- | --- | --- |
| 0 | `docs/standards/` core principles, development standards, documentation standards and glossary | Terminology, structure and preservation |
| 1 | Security policy, quality gates and system design | Restricted artifacts, verification and work division |
| 2 | [November source](../../docs/registry/git-checkpoint-20261117.md), [December source](../../docs/registry/git-checkpoint-20261223.md), [sales review](../user/WI-20261223-ATS-032-summary.md), [prior publication review](../user/WI-20261223-ATS-037-summary.md) | Evidence boundaries and source availability |

## Evidence pointers

- [README](../../README.md#build-retention) outlines retention and recovery.
- [Operating decisions](../../docs/current-operations.md) trace the pilot, download block, removal of test track 221, mail replacement, backup and original sales steps. WI023 changes the schedule observed at WI016. WI032 adds local recovery evidence to WI018.
- [Index](../../docs/index.md#dated-decision-history) keeps dated records together after the guides. Each version has ten dated disclosures and one historical V1 disclosure.

## Commands and checks

1. `git status --short`, `git branch --show-current` and `git rev-parse HEAD` identified a pre-existing modified index on `main` at `72416b747527149bb4144a86803f651df5c8f447`. Snapshot the local bytes separately before editing. Use `git show 72416b7:docs/index.md` for the public base.
2. The first path check found 49 public links into the local build tree. Only the public index labels these targets as local, preserving the original title and relative path. Discovery commands using Windows wildcard paths and default CP949 failed initially. Directory filters and explicit Python UTF-8 input and output resolved those errors.
3. An inline Python check compared the heading lists after sorting and removing the new dated-history heading. It extracted the ten archive bodies in order, joined them and compared with the original dated block, allowing only the 49 link-format changes on the public side. Both passed. The navigation sections before the archive matched byte for byte.
4. Both comparison copies now use the `.md.snapshot` suffix to keep them outside Markdown discovery. The rename preserved both byte counts and SHA-256 digests. The original private snapshot remained unchanged throughout the follow-up.
5. Run `DocValidator(Path.cwd()).validate_document_index()` from `.agents/skills/validate-docs/scripts/validate_docs.py`. The first check reported four orphan documents. Both navigation sections now link the October 21 authentication draft, November 6 source review, November 7 listening checks and November 17 taxonomy display record. The same check then reported zero orphans. Removing just the added table in memory reproduced both prior index hashes. This checks index coverage only. Repository-wide link errors remain a separate review.
6. Compare Markdown links and dependency paths with `git ls-tree -r --name-only 72416b7` plus the selected new files for publication, and against the filesystem locally. Check local fragments against destination headings. The public index passed 390 references, the working index 667, the README 14 and the guide 22. No external URLs were fetched. `git diff --check -- README.md docs/index.md` passed in the working tree.

| Index | Original lines | Preserved headings | Result SHA-256 |
| --- | ---: | ---: | --- |
| Public candidate | 3,150 | 126 | `3f35cc754c6343ec887eb2e92eca9b3fab07f7783dc3248d03e544988ffb29d6` |
| Local working copy | 4,186 | 182 | `0703fa6509f4a2cd859a13814a72e72e736b2688c029ab12c07a74e0e92f1be1` |

## Risks and rollback

The working index contains additional material. Publish only the public
candidate after final review. To reverse, restore the pre-edit local snapshot
after checking intervening edits, undo only this README change and retire
the new guide with its incoming links. Keep the historical evidence. These
were static checks. No browser rendering, application build, service check,
external request, Git write or backup execution formed part of WI039.
