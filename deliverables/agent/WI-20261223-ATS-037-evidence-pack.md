---
version: 1.0
last_updated: 2026-12-23
project: ATS
owner: CR
category: evidence-pack
status: confirmed
dependencies:
  - path: WI-20261223-ATS-037-handoff.md
    reason: Independent review scope
  - path: ../user/REQ-20261223-ATS-004.md
    reason: Approved reconstruction and privacy boundaries
---

# Evidence Pack for WI-20261223-ATS-037

## Summary

CR verified the proposed source selection on Windows on December 23, 2026 KST.
The 81 file targets were covered. An additional link to an excluded directory
needed correction. The MA delegated that single edit to CR and owns final
verification of the resulting publication tree.

## Scope and acceptance

- [x] Compare source dependencies, publication exclusions and historical records.
- [x] Check the repaired destinations and report additional findings to the MA.
- [x] Exercise offline cases independently and preserve operational boundaries.

## Reference documents

The [handoff](WI-20261223-ATS-037-handoff.md) uses
`.claude/config/context-injection-rules.json` for cr, review, required tiers 0 and 1.

| Tier | Inputs | Purpose |
| --- | --- | --- |
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` | Scope, source integrity, records and terms |
| 1 | `docs/policies/{security-policy,quality-gates}.md`, `docs/architecture/system-design.md` | Privacy, checks and review responsibilities |
| 2 | [Current entry](../../docs/index.md#current-decision-entry), [November checkpoint](../../docs/registry/git-checkpoint-20261117.md), [local results](../user/WI-20261223-ATS-032-summary.md), [request](../user/REQ-20261223-ATS-004.md) | Source custody, historical evidence and approved scope |
| 2 | [WI033](WI-20261223-ATS-033-evidence-pack.md), [WI034](WI-20261223-ATS-034-evidence-pack.md), [WI035](WI-20261223-ATS-035-evidence-pack.md), [WI036](WI-20261223-ATS-036-evidence-pack.md) | Selection, exclusions, links and separate build evidence |

No React changes were in scope.

## Evidence pointers

| Review input | Git identity |
| --- | --- |
| Published baseline | `30fc8957da2533c6a9b759e7342f92ea89b1ac6c` |
| Local clean checkout tested by CR | Tree `999357fe4c8626325875a66c79f1c9e139b3bcd6` |
| Local selection with initial documentation | Tree `683156b8c56b77da2f6b42940e1ef134ec5faa1b` |

The two temporary trees may be unavailable in later clones. The second tree
matched all 39 changed objects in the first tree. It had 46 added files,
112 modified files and no deletions against the baseline. These counts precede
the supplementary edit, the October request attribute and final reports.
Use the [QA object table](WI-20261223-ATS-036-evidence-pack.md#checkout-and-attribution)
to compare the source directories in a later checkout.

CR changed [one link in the earlier mail review](WI-20261222-ATS-002-evidence-pack.md#L55)
and added this pack and the [user summary](../user/WI-20261223-ATS-037-summary.md).
The original review linked to the local-only receipt trial directory.
The [public scope note](../../scripts/validation/offline-rehearsals.md#scope-of-reconstruction)
now explains why its launchers remain excluded. The original working file,
index and HEAD all matched blob `8e18d74833c690199d34dde0acd0830111e89b16`.
The result matched a single byte-string replacement in the original blob,
with ID `fed410fe431dd5f5963429b14211f0448481d39d`. The heading occurs once.
The baseline search for the original SHA-256 in tracked Markdown, JSON,
text and SHA-256 records found no registered digest for this file.

## Commands and outputs

1. Compare `git ls-tree -r -z` for the baseline and proposed tree. Read the
   Markdown blobs with `git cat-file --batch`. Resolve inline links relative
   to their parent, decode URL paths and check fragments separately. All
   81 file targets remained on local disk. The selection covered 16 references
   to eight files directly and redirected 207 references to 73 files through
   labeled summaries. All 13 distinct original heading fragments on redirected
   links survived. After masking links, only the approved index entry and
   metadata changed in those documents. The directory correction above is
   separate. Ignored build receipts, retained historical snapshots and
   illustrative paths remain outside the 81-file check.
2. Inspect additions from `git diff --unified=0 30fc895 <tree>` for personal
   paths, recipient addresses, keys, authentication material, identifiers and
   long tokens. The matched email literals used the reserved example.invalid
   domain. Address literals were loopback, documentation or known test
   fixtures. The long matches resolved to source paths, code identifiers
   and integrity checks. There were no private payloads in the selection.
3. Run `git check-ignore --no-index -v -z --stdin` over the applicable
   `git ls-files --others --ignored --exclude-standard -z` results. The
   shared rules covered 140 existing files. Sixteen negative controls
   remained visible, including future exports, new source, evidence,
   guide material and the public host guide. All 757 existing files in
   the local WI034 block matched exact rules in this checkout. There were
   756 older records and one script, with no duplicates, wildcards or
   intersection with either Git tree. No private file contents were needed.
4. Compare `git ls-files --eol`, `git check-attr text whitespace` and
   `git hash-object --no-filters` for the October 24 request. The additional
   path-specific attribute retained its CRLF bytes. The monitor differs from
   the baseline only at the last line ending. `git diff --check` passed
   for the supplementary correction. An initial Windows search used a
   wildcard as a literal path. Retrying with the directory and an
   `rg -g` filter resolved the search without changing files.

## Tests

On Python 3.14.3, run each module below separately with
`python -I -S -B -X utf8`. CR loaded each test by path with `runpy.run_path`,
prepended its directory to `sys.path` and ran the module's test cases with
`unittest`. A Python audit hook rejected process starts, browser opens,
socket bind or connect, DNS lookups and file writes outside temporary
storage or inside the checkout. No denied events occurred.

| Module | Passed |
| --- | ---: |
| `scripts/deployment/b2_evening_live/test_continue_server.py` | 9 |
| `scripts/deployment/b2_evening_live/test_continue_pc.py` | 8 |
| `scripts/deployment/b2_evening_live/test_continue_route.py` | 13 |
| `scripts/deployment/host-hardening/test_candidates.py` | 6 |
| `scripts/validation/vps-selling-web/test_operator.py` | 6 |
| `scripts/validation/test_sales_load.py` | 9 |

All 51 tests passed. They overlap WI036. Node 24.14.0 passed
`node scripts/validation/feature-trial/local-mixed-audio-controls.cjs`
without arguments. The operator test used simulated responses.

The [monitor checks](WI-20261223-ATS-033-evidence-pack.md#commands-and-results)
passed for all 13 dependencies. The six direct file hashes and the four
[WI022 source hashes](WI-20261223-ATS-022-evidence-pack.md#commands-and-tests)
also matched. In memory, the rendered route matched its expected digest
and agreed with the PC and server dates. Python parsing passed for the two
operator mail modules, existing relay, Windows operator, historical audio
fixture and three embedded shell-script Python blocks. The mail control and
relay agreed on the required JAR digest. No mail bundle or live input was used.

## Risks, rollback and follow-up

The MA owns comparison of the final selection, including the supplementary
link, before publication. To withdraw this WI, omit its reports and reverse
only the link replacement after checking the recorded blobs. Keep every
excluded original and all historical receipts. CR made no Git writes.

Source recovery depends on separately retained runtime artifacts, private
credentials and data for any operational exercise. This review left the
[reservation](../user/WI-20261223-ATS-023-summary.md), access rules, pilot
and original download block untouched. No deployment, provider request,
mail submission, real load, payment, backup or restore was performed.
