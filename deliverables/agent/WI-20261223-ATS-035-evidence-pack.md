# Evidence Pack · WI-20261223-ATS-035

## Summary

DocOps reconciled 223 relative links from 118 Git documents to 81 local-only files against the proposed public selection on Windows, December 23, 2026 KST.

## Scope and acceptance

- [x] Identify the original references in `30fc8957da2533c6a9b759e7342f92ea89b1ac6c` using Git blobs. Preserve the local working copy of the documentation index.
- [x] Distinguish selected source, dated reservations and public summaries. Preserve historical findings, hash registers, client materials and private records.
- [x] Verify paths and headings against the combined WI033–035 selection. Leave independent clean checkout, publication and remote comparison to the remaining chain.

## Reference documents

The [handoff](WI-20261223-ATS-035-handoff.md) assigns DocOps documentation review under `.claude/config/context-injection-rules.json` with required tier 0 and the following supplied references.

| Tier | Inputs | Use |
| --- | --- | --- |
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` | Evidence, language, terminology and source integrity |
| 1 | `docs/policies/{security-policy,quality-gates}.md`, `docs/architecture/system-design.md` | Data exclusions, checks and ownership |
| 2 | [Decision entry](../../docs/index.md#current-decision-entry), [November 6](../../docs/registry/git-checkpoint-20261106.md) and [November 17](../../docs/registry/git-checkpoint-20261117.md) | Historical preservation and publication scope |
| 2 | [Approved scope](../user/REQ-20261223-ATS-004.md), [reservation](WI-20261223-ATS-023-evidence-pack.md), [local sales results](../user/WI-20261223-ATS-032-summary.md) | Separate observations, rehearsals and pending results |

No React changes were involved.

## Evidence pointers

| Group | Treatment |
| --- | --- |
| 8 original targets, 16 links | The two WI023 records, five operator mail files and the historical mixed-load Python target use their existing paths. The [backup request](../user/REQ-20261223-ATS-002.md) and WI019–023 handoffs, summaries and evidence comprise 16 selected records. |
| 1 original target, 7 links | The [public host guide](../../deploy/single-vps/runbooks/host-hardening-public.md) preserves the section 5 anchor. The original stays local. |
| 72 original targets, 200 links | The [dated registry](../../docs/registry/git-checkpoint-20261223.md) groups records by decision, work ID and verification limits. Client binaries, private originals and generated previews stay local. |
| 108 referring documents | 107 clean files received link-label and destination changes only. The proposed `docs/index.md` uses the baseline blob plus 12 repaired links, one current entry and version/date metadata. The local chronology was left intact. |
| Shared `.gitattributes` | Only `deliverables/user/REQ-20261024-ATS-001.md` gained the `whitespace=cr-at-eol` rule in this WI. The existing nested `-text` setting and the other WI's monitor rule remain in force. |

The October 26 WI004 allowlist is a historical snapshot. Its hashes matched 64 referring files at the baseline. Retrieve their earlier contents from the original commit when checking those hashes. The active sales readiness runbook required no edit. No referring file overlapped the [96-document recovery register](../../docs/registry/development-history-recovery-20260909.md) by path or SHA-256.

## Commands and tests

1. Use `git ls-tree -r --name-only -z 30fc895` and read tracked Markdown with `git cat-file --batch` on `30fc895:<path>` or `git show 30fc895:<path>`. Resolve inline Markdown destinations against each parent directory after removing fragments and queries and decoding paths. Intersect with the original `git ls-files -o --exclude-standard -z` snapshot taken before exclusions changed. The local audit list `build/ats040/wi035-links.json` holds source, target, URL and original line for all 223 occurrences. A clean checkout cannot recover the old untracked inventory.
2. For each original occurrence, compare the corresponding link in the selected file. All 81 targets had a direct or summarized destination. All 30 original fragments were preserved. The 208 destination fragments matched Markdown headings or existing source line numbers. The other 15 links go to files without a fragment. The new registry and 16 backup records had no unresolved relative destinations in the proposed selection.
3. Compare baseline and edited documents after masking inline links and accounting for the dated index addition and metadata. No other text changed. Compare SHA-256 of the original Git blobs with the recovery register and October snapshot. No hash or approval record was regenerated.
4. Run `git diff --check HEAD --` with the selected tracked paths and `.gitattributes`. The final default check passed. `git ls-files --eol` retained CRLF in both index and working copy for the October 24 request. `git hash-object` with and without `--no-filters` returned the same blob, `65bf8d0afcf40dab10e18d35c9cbae71a0285783`. The attribute adjustment did not alter the file contents.

The local selection list is `build/ats040/wi035-selected.txt`. Review the shared attributes separately and use the proposed `build/ats040/overlay/docs/index.md` for the Git index entry. These local aids are excluded from publication.

An initial inventory command exceeded the Windows command length limit. Using the local link list resolved it. A pre-write assertion stopped on a tracked CRLF document. A line-ending-aware comparison preserved all existing endings. The initial default whitespace check then flagged the carriage return on its edited line 64. The single-path rule resolved this while retaining normal whitespace checks. Git also reported ordinary LF normalization warnings for two existing mixed-ending working copies.

## Risks and rollback

The check covers the specified inline references. It does not cover every historic path in prose, metadata, ignored build evidence or external URLs. Historical counts and hashes refer to their original files. The proposed selection requires the operator and validation sources supplied by WI033 and WI034.

For rollback, reverse only the selected link and registry additions and the scoped whitespace rule. Compare each file with the original Git blob before applying a reversal. Preserve the separate local index, all prior work and all private originals. This WI performed no Git writes, remote or provider access, schedule change, mail delivery, capture or restore.

[User summary](../user/WI-20261223-ATS-035-summary.md)
