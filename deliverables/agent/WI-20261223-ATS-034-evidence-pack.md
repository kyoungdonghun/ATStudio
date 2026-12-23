---
version: 1.0
last_updated: 2026-12-23
project: ATS
owner: re
category: evidence-pack
status: confirmed
dependencies:
  - path: WI-20261223-ATS-034-handoff.md
    reason: Scope, constraints and reconstruction criteria
---

# Evidence Pack for WI-20261223-ATS-034

## Summary

The reliability engineer selected four unchanged files from 31 validation candidates, retained 25 single-use files locally and checked exclusions on Windows on 2026-12-23 KST. The baseline was main at `30fc8957da2533c6a9b759e7342f92ea89b1ac6c`.

## Scope and DoD

- [x] Classify all 56 candidates and identify dependencies for the offline checks.
- [x] Preserve originals. No deployment, external call, real load, Git write or scheduler change.
- [x] Check targeted ignore rules, document limitations and hand over for clean-copy QA and review.

## Reference documents

| Tier | Injected context | Use |
|---|---|---|
| 0 | `docs/standards/core-principles.md`, `development-standards.md`, `documentation-standards.md`, `glossary.md` | Private data, tests, document format and terminology |
| 1 | `docs/policies/security-policy.md`, `docs/policies/quality-gates.md`, `docs/architecture/system-design.md` | Public release boundaries and paired reports |
| 2 | [Handoff](WI-20261223-ATS-034-handoff.md), [REQ](../user/REQ-20261223-ATS-004.md), [decision entry](../../docs/index.md#current-decision-entry), [checkpoint](../../docs/registry/git-checkpoint-20261117.md), [reconstruction](../../scripts/reconstruction/README.md), [recent local checks](../user/WI-20261223-ATS-032-summary.md) | Rehearsal scope and dated evidence |

Applied `.claude/config/context-injection-rules.json` for re, required tiers [0], local QA. No React work.

## Evidence pointers

[Offline instructions](../../scripts/validation/offline-rehearsals.md) and [summary](../user/WI-20261223-ATS-034-summary.md) accompany this selection. Paths below are relative to `scripts/validation/`.

| Included source | Reason |
|---|---|
| [feature-trial/local-mixed-audio.cjs](../../scripts/validation/feature-trial/local-mixed-audio.cjs) | Shares origin and request-limit checks. The browser client runs only as the main entry point. |
| [feature-trial/local-mixed-audio-controls.cjs](../../scripts/validation/feature-trial/local-mixed-audio-controls.cjs) | No-argument mode exercises controls with Node built-ins. |
| [mixed-load/local_target.py](../../scripts/validation/mixed-load/local_target.py) | Synthetic subscription at line 63, pinned pilot JAR and temporary database. Import only. |
| [vps-selling-web/test_operator.py](../../scripts/validation/vps-selling-web/test_operator.py) | Tests the tracked operator with isolated temporary files and mock starts. The test host is from a documentation address range and the key strings are synthetic. |

| Left outside the publication set | Count | Reason |
|---|---:|---|
| Remaining `mixed-load/` CJS files | 7 | The older pilot UI and five-user scenarios depend on VPS runners. Even the isolated and test drivers import them. |
| `vps-sales/` | 5 | Historical sale packaging, browser checkout and remote launch. |
| `vps-selling-receipt/` | 9 | Server, transport and snapshot reconciliation from a prior operator workflow. |
| Other untracked `vps-selling-web/` files | 6 | Server packaging and temporary forwarding. Existing tracked files remain untouched. |
| `scripts/deployment/maintenance/` | 20 | Single-use retirement launcher, service definitions, local tests, provisioning and notes. |
| Main and test Java `service/maintenance/FixedTrack221*` | 5 | Four implementation classes and one test coupled to that action. [Build rules](../../build.gradle) already exclude those classes from sales and B2 variants. |

[Ignore rules](../../.gitignore) after line 89 matched 140 existing untracked files. These comprise 116 output files (113 B2 package files, two QA JARs and a PDF), six client proposal or preview files, 15 client guide assets, two attachments and one private recovery note coordinated with WI-033. No blanket rule covers output, deliverables, maintenance code, validation code or client-guide builders. The root historical manifest remains visible for separate evidence review.

## Commands and tests

| Reproduction | Local result |
|---|---|
| `git ls-files --others --exclude-standard` scoped to the source directories above | 56 candidates. Comparing a SHA-256 inventory over sorted paths and file hashes before and after rule changes found no change. |
| `git check-ignore --no-index -v -z --stdin` with paths from `git ls-files --others --ignored --exclude-standard -z` under the five affected areas | 140 matches from newly added rules. Every file still existed. Fourteen negative controls remained visible, including a future B2 revision, a new QA result, both guide builders, the public recovery guide and ordinary source and evidence paths. |
| `git diff --check -- .gitignore` | Clean. Git warned of CRLF to LF normalization. |
| `node --check` for both included CJS files, then the three commands in [offline instructions](../../scripts/validation/offline-rehearsals.md) | Both syntax checks and the control script passed. Six operator tests and nine existing sales tests passed. A second operator test invocation with a Python audit hook blocking subprocess launch, browser open, socket bind and connect also passed. |
| `python -B` with `runpy.run_path` on the fixture and operator test, plus import of `test_sales_load` | All 12 observed project module paths and the Java fixture helper were tracked. No target started. All ten guide links resolved locally. |

An initial PowerShell brace expansion failed to parse and two `rg` path globs failed on Windows. Explicit paths and `-g` filters recovered the inventory. These were read-only inspection failures.

## Local exclusions applied by MA

The separately prepared, unpublished block for this checkout contains 757 root-relative file names without wildcards. The 756 untracked documents dated before 2026-12-23 comprise 69 REQs, 214 summaries, 246 evidence packs and 227 handoffs including two named variants. The sole script is the historical `vps-selling-web/temporary-forward.sh`, which contains an old network address. No address or list of private documents is reproduced here.

Comparing `git ls-files --others --exclude-standard -z` with the same command plus `--exclude-from=build/ats040/local-private-exclude.txt` removed exactly those 757 entries from the listing. All 25 maintenance files and the 30 December 23 REQ/WI files then visible remained listed. The reliability engineer prepared and tested the block without changing Git metadata.

MA appended the reviewed block to this checkout's `.git/info/exclude` and verified that all previous bytes remained unchanged. The before-and-after status comparison showed exactly the 757 selected paths removed from view, with no tracked paths in the selection. To reverse this local change, remove only the lines from the WI-20261223-ATS-034 BEGIN marker through its END marker. This restores visibility without touching originals.

## Risks, rollback and follow-up

The offline tests do not validate current pilot JAR compatibility, a VPS, provider behavior, restoration or sales access. Keep the public file selection explicit because other unselected scripts remain visible to Git. To roll back, withdraw the four selections, guide and reports from the proposed publication and reverse only the added ignore block while preserving every local original. WI-036 and WI-037 own clean-copy verification and independent review.
