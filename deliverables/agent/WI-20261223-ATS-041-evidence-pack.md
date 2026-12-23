# Evidence Pack · WI-20261223-ATS-041

## Summary

SE applied the [independently reviewed subset](WI-20261223-ATS-040-evidence-pack.md) on December 23, 2026 KST in the local Windows checkout of main at `72416b747527149bb4144a86803f651df5c8f447`. **73,573 generated files totaling 1,568,749,252 logical bytes were removed**. [Scope](../user/REQ-20261223-ATS-005.md) · [Handoff](WI-20261223-ATS-041-handoff.md) · [User report](../user/WI-20261223-ATS-041-summary.md)

## Scope and acceptance

- [x] Match MA clearance to WI040 SHA-256, file count and byte total. Every approved row exactly matched a [WI038](WI-20261223-ATS-038-evidence-pack.md) source row, leaving precisely the two held JARs.
- [x] Verify exclusive access and identity before each literal file operation. Confirm absence per row and recheck the full set afterward.
- [x] Compare retained files and dependency hashes before and after. No directory removal, Git write, runtime, schedule, database, network or deployment actions by SE.

## Reference documents

SE used `.claude/config/context-injection-rules.json`, required tier 0, for the local cleanup.

| Tier | References | Purpose |
| --- | --- | --- |
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` | Scope, implementation and evidence |
| 1 | `docs/policies/{security-policy,quality-gates}.md`, `docs/architecture/system-design.md` | Data handling and review |
| 2 | [Entry](../../docs/index.md#current-decision-entry), [checkpoint](../../docs/registry/git-checkpoint-20261117.md), [WI032](../user/WI-20261223-ATS-032-summary.md), WI038 and WI040 above, local-only prior WI127 evidence at `deliverables/agent/WI-20261213-ATS-127-evidence-pack.md` | Boundaries, selection and controls. No React changes. |

## Evidence pointers

Local evidence stays under ignored `build/cleanup1223/`. No local manifest or script is part of the public report.

| File | SHA-256 |
| --- | --- |
| w38/candidates.jsonl | `4267d47030c3c7c226324bf2dd49f99f044687c13a575d1b3fe490c5d873b26d` |
| w40/allow.jsonl | `1da311d6d3a71a24cb6fe47d99dc6e6298d4369c26f744fa92c28fe0bb6a5242` |
| w40/before.jsonl | `f69ee25f26065afce19514411733366657f7327345b7964ff7bc04a895cbf44e` |
| w41/retire.ps1 | `9ba615fd6d411ac4417bb729df1d8ff2131df967e551c947db74a024d06b4402` |
| w41/execution.csv | `689d189b8cfda0fdf9f246fb28acd8ac71f08475b278891b553e56101b9fdf5d` |

The local script adapts WI127. Lines 45–97 check canonical and physical paths, all ancestors, attributes, single-link identity, alternate streams, exclusive read with delete access, length and SHA-256. Lines 103–194 check Git root, branch, HEAD, tracked and nonignored build entries, active JVMs, dependency hashes, duplicate peers, scope patterns and inventory membership. Lines 195 onward gate the operation and verify the result. The only deletion statement at line 223 uses PowerShell `Remove-Item -LiteralPath` for a single verified file. The handle closes immediately before removal. The checks do not make that interval atomic.

## Commands and tests

PowerShell 7.7.0, from the checkout root. `git rev-parse HEAD`, `git branch --show-current`, `git ls-files --cached --others --exclude-standard -- build/` and `git check-ignore build/` matched the expected checkout and exclusion. The JVM check permitted only a Gradle daemon with no direct project or build argument. WI040 records limits of the process review.

- `w41/retire.ps1 -Mode SelfTest` rejected 12 invalid or protected paths and accepted one valid pattern.
- `Preflight` passed. One guarded `Apply` repeated preflight, removed the exact approved set in order and completed the audit. Both used the WI040 review hash and expected totals above. The local log records cumulative counts every 100 rows, every JAR and the final total. Reconciliation of 751 entries against the approved sequence passed. File removal ran 18:26:31–18:31:45 KST.
- The default scratch exclusion is `build/cleanup1223/`. Both preflight runs matched the WI040 baseline. The final scan matched baseline minus exactly the approved rows, with zero unexpected missing, new or changed files. Across the scanned build tree, counts fell from 164,443 to 90,870 and logical bytes from 6,855,093,685 to 5,286,344,433. SHA-256 coverage fell from 357 to 343 build files when 14 JARs were removed.
- All three retained peers matched before and after. Both held JARs remained. The upload, private upload and output trees retained 122, 0 and 119 files respectively. Checks there compared paths, sizes and modification times only. Monitor, alert, NHN, PC, operator, pricing, archive and rollback pins matched before and after.

Read-only checks at the same checkpoint while local evidence exists and before further builds change the baseline follow below.

```powershell
python -B build/cleanup1223/w40/state.py after
python -B build/cleanup1223/w40/pins.py
```

## Risks and rollback

The logical reduction excludes temporary evidence and does not measure free disk space. Duplicate JARs can be restored from matching peers with hash verification. Recreate generated classes and caches using isolated builds. Superseded binaries may require historical sources and settings. Byte-identical reconstruction is unverified. Git cannot restore ignored files. Keep historical evidence unchanged. WI042 owns independent validation. This cleanup gives no assurance about live backup execution, service health, mail, payments or production recovery.
