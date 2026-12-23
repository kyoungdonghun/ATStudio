# Evidence Pack · WI-20261223-ATS-038

## Summary and scope

SE selected **73,575 files · 1,709,895,761 logical bytes** for independent review on December 23, 2026 KST. Windows local checkout, main at `72416b747527149bb4144a86803f651df5c8f447` with unrelated edits. [Approved scope](../user/REQ-20261223-ATS-005.md) · [Handoff](WI-20261223-ATS-038-handoff.md) · [Summary](../user/WI-20261223-ATS-038-summary.md).

- [x] Separate generated intermediate files, identical copies and superseded local trial binaries.
- [x] Hand off an ignored, exact path, length, SHA-256 and group list to WI040 and MA. No deletion, build, deployment, network, database, scheduler or Git write.

## Reference documents

Rules from `.claude/config/context-injection-rules.json` for SE, local inventory, required tier 0. Prior work and code references follow the handoff.

| Tier | Documents | Use |
| --- | --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope, terms, evidence handling |
| 1 | docs/policies/{security-policy,quality-gates}.md and docs/architecture/system-design.md | Local handling and review |
| 2 | docs/index.md, docs/registry/git-checkpoint-20261117.md, December 13 WI125–127 and December 23 WI032–037, REQ005 | Release history, reconstruction and retained files |

## Evidence pointers

Local decision input under `build/cleanup1223/w38/` is **candidates.jsonl** with SHA-256 `4267d47030c3c7c226324bf2dd49f99f044687c13a575d1b3fe490c5d873b26d`. Only WI040's independently accepted subset can advance to WI041. The earlier inventory is superseded. Only its hash remains in initial.sha256.

| Group | Files | Logical bytes | Basis |
| --- | ---: | ---: | --- |
| gradle-class | 73,222 | 451,785,252 | Application and test compiler outputs in isolated workspaces |
| compiler-cache | 156 | 39,814,907 | Gradle previous compilation data |
| gradle-cache | 181 | 88,600,383 | Isolated Gradle 9.3.0 task history and file hash caches |
| duplicate-jar | 4 | 282,457,670 | Retained byte-identical copies |
| retired-jar | 12 | 847,237,549 | Superseded trials |

- The October 25 [mail build](WI-20261025-ATS-008-evidence-pack.md#L42) produced two undeployed test JARs. The October 29 intermediate (`WI-20261029-ATS-010-evidence-pack.md#L51`) retains its identical original at the top of WI010. Keep original 517b and final 94b2 for JDBC and backup tooling.
- November 5 first local candidate (`WI-20261105-ATS-003-evidence-pack.md#L90`) and v1 (`WI-20261105-ATS-008-evidence-pack.md#L121`) precede v2. Retain v2 (`WI-20261106-ATS-019-evidence-pack.md#L133`), November 7 v3–v5 and release archives given their deployment or recovery history. The December 6 rehearsal (`WI-20261206-ATS-005-evidence-pack.md#L26`) used a superseded patch. WI006 (`WI-20261206-ATS-006-evidence-pack.md#L29`) identifies the original and final pilot JARs. Keep both final copies including guard proof. Its rehearsal uses the name pilot-repair for a staged copy of the final binary.
- Previous holds (`WI-20261213-ATS-126-evidence-pack.md#L29`) include the mail sender, backup and application packages. Keep December 12 WI011 and WI020 because [validation](../../scripts/validation/verify_b2_wi020.py#L6) explicitly reads WI011. Keep December 13 WI007, WI029, WI031, WI044–046 and WI111. [WI047](WI-20261213-ATS-047-evidence-pack.md#L60) rebuilt a review copy identical to the [WI044 input](../../scripts/deployment/b2_release_check/release_046.py#L22).
- Historical 11A and 11B test JARs precede [11C](WI-20261220-ATS-037-evidence-pack.md). Keep 11C and all isolation archives. Two older ZIPs contain Python files different from 12C1. In [integrated builds](WI-20261220-ATS-056-evidence-pack.md#L39), retain 28b5 and 13r. Copies under 3867 and 614d have the same JAR digest as 28b5. Historical verification by original folder may fail.
- [WI117 and WI135 baselines](../../scripts/validation/sales_read_restart.py#L17) appear in historical comments. Keep the live and archive pins. The [first WI135 build](WI-20261220-ATS-135-evidence-pack.md#L25) and [two preliminary PC builds](WI-20261223-ATS-010-evidence-pack.md#L32) preceded final packaging. Keep WI139, before and final PC copies, NHN, current sales builds and [pricing classes](../../scripts/validation/sales_pair_check.py#L11). Keep build/classes and resources for the Java bridge.

## Commands and verification

- `git --no-optional-locks status -sb`, `git rev-parse HEAD`, `git ls-files build` and `git check-ignore build/cleanup1223/w38/candidates.jsonl` confirmed prior changes, zero tracked build paths and ignored output. Searched scripts, deploy and dated evidence by path and digest. Compared isolation ZIP members in memory.
- Local Python 3.14 inventory, `select38.py` followed by `review.py`. Before application, `python -IBS build/cleanup1223/w38/review.py` validates the adjusted shape and reports the aggregate identity. It does not rehash every original. Initial scan checked ancestors, file ID, timestamp and size before and after each digest and rejected links, hard links and duplicate paths. Four duplicate JARs matched their retained counterparts by size and full SHA-256. The final selection excludes v2 and adds the two historical baselines above.
- No JUnit, Gradle or frontend tests ran for this selection. WI040 must check current dependencies, locks and hashes independently. Skip drift or uncertain use. No application changes to revert. Preserve the evidence and disregard this list if superseded. Only four duplicate JARs have confirmed byte-for-byte keepers. Future removal can require fresh compilation and prevent exact reproduction of old trials.
