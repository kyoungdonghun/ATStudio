# Evidence Pack · WI-20261223-ATS-040

## Summary and scope

CR, Windows local, 2026-12-23 KST, main at `72416b747527149bb4144a86803f651df5c8f447` with existing working changes. [Scope](../user/REQ-20261223-ATS-005.md) · [Handoff](WI-20261223-ATS-040-handoff.md) · [Summary](../user/WI-20261223-ATS-040-summary.md).

- [x] Reconcile WI038's final 73,575 rows and 1,709,895,761 logical bytes. Release an exact subset of 73,573 rows and 1,568,749,252 bytes for MA and WI041. Hold two rows totaling 141,146,509 bytes.
- [x] Verify retained dependencies and capture a baseline before disposal. No removal, application startup, deployment, schedule change, remote operation, private configuration access or Git mutation by CR.

## Reference documents

CR inventory review under `.claude/config/context-injection-rules.json` and the handoff.

| Tier | References and purpose |
| --- | --- |
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` governs scope and evidence. |
| 1 | `docs/policies/{security-policy,quality-gates}.md` and `docs/architecture/system-design.md` govern privacy, checks and roles. |
| 2 | [Entry](../../docs/index.md#current-decision-entry), [source checkpoint](../../docs/registry/git-checkpoint-20261117.md), [WI032](../user/WI-20261223-ATS-032-summary.md) and WI033–037, local-only review `deliverables/agent/WI-20261213-ATS-126-evidence-pack.md` and WI125/127, [WI038](WI-20261223-ATS-038-handoff.md). No React changes. |

## Evidence pointers and results

The private local inventory is under ignored `build/cleanup1223/`. Git tracked zero paths under build. The baseline omits that scratch tree. It covers 164,443 build files totaling 6,855,093,685 bytes and includes SHA-256 for 357 build files including JARs, ZIPs and TARs. Path, size and modification time cover the remaining files. Uploads, private uploads and output received metadata checks only. Their respective counts and bytes were 122 / 619,625,312, 0 / 0 and 119 / 91,934,203. No reparse points or multiple hard links were observed in those inventories. No source, original media, client handoff, receipt, database, archive ZIP or TAR was approved for removal.

| Group | Files | Logical bytes |
| --- | ---: | ---: |
| Gradle Java outputs | 73,222 | 451,785,252 |
| Compiler history | 156 | 39,814,907 |
| Gradle project caches | 181 | 88,600,383 |
| Duplicate JARs | 3 | 211,716,540 |
| Superseded JARs | 11 | 776,832,170 |

- Retain the single-class pilot repair documented in the local-only `deliverables/agent/WI-20261206-ATS-005-evidence-pack.md`. Its load rehearsal script pins that exact file. Keep the original integrated path used by [WI052](WI-20261220-ATS-052-evidence-pack.md) and [WI053](WI-20261220-ATS-053-evidence-pack.md), even with a byte-identical peer.
- Rehashed matching retained copies for the October 29 intermediate, the December 13 WI047 independent test copy and an unreferenced integrated JAR. The [release tool](../../scripts/deployment/b2_release_check/release_046.py#L22) reads the retained WI044 input. Keep WI045 and WI046 and their predecessors. All operational source trees remain outside the inventory.
- Superseded JARs comprise two October 25 candidates, two November 5 listening trials, two early December 20 storefront bundles, three previous pricing builds and two December 23 PC intermediates. [Restart selection](../../scripts/validation/sales_read_restart.py#L17) retains two historical hashes in comments. Its executable branches use the retained pricing and explicit WI135 archive. Keep all [journey variants](../../scripts/validation/sales_journey.py#L214), the [pricing compiler tree](../../scripts/validation/sales_pair_check.py#L9), WI139, WI010 before and final, the 11C bundle and all isolation packages. The root Java output remains available to the [online fixture](../../scripts/deployment/backup/test_online_java_bridge.py#L20).
- [WI023](WI-20261223-ATS-023-evidence-pack.md) owns the dated backup schedule. Local hashes passed for the PC entry, monitor, its 13 dependencies, the [alert JAR](../../scripts/validation/feature-trial/operational_mail_trial.py#L26), four NHN dependencies, two offline kits, PC and browser, retained historical operator and pricing archives, the application documented in the local-only `deliverables/agent/WI-20261213-ATS-111-evidence-pack.md` and WI111/112 rollback scripts. No backup capture, restore, live mail or payment was verified here.

## Commands and tests

From the repository root, CR ran `git rev-parse HEAD`, `git status --short --branch`, `git ls-files -- build`, source searches and the following preflight. Some initial Windows wildcard paths failed under rg. Explicit paths and Select-String resolved those lookups. Run the review without its original `--write` flag to avoid rewriting the decision. The baseline was created once with `state.py before`. WI041 can run `state.py check` before application and `state.py after` following complete application.

```powershell
python -I -B -S build/cleanup1223/w40/pins.py
python -I -B -S build/cleanup1223/w40/review.py 4267d47030c3c7c226324bf2dd49f99f044687c13a575d1b3fe490c5d873b26d
```

Each accepted file passed namespace, baseline size and timestamp, regular file identity, ancestor reparse checks, single-link, Windows exclusive read, SHA-256 and type checks. A separate raw-line comparison confirmed the exact subset and the two holds. Visible process, service and task arguments showed zero direct matches across 58 approved build roots at 18:21 KST. Some process arguments were unavailable, including two mysqld processes. The read check describes only the inspection instant.

| Local file | SHA-256 |
| --- | --- |
| w38/candidates.jsonl | `4267d47030c3c7c226324bf2dd49f99f044687c13a575d1b3fe490c5d873b26d` |
| w40/before.jsonl | `f69ee25f26065afce19514411733366657f7327345b7964ff7bc04a895cbf44e` |
| w40/allow.jsonl | `1da311d6d3a71a24cb6fe47d99dc6e6298d4369c26f744fa92c28fe0bb6a5242` |
| w40/held.jsonl | `f3635adf3e84cde869a7141bc739cf5a41c184f6766f7bca640706bb75848af2` |
| w40/protected.jsonl | `7e6580fa7b7b1c25e1c50eb86aa565deb3d0be24c7536b4d6c87e70f035a72d6` |

## Risks and rollback

WI041 must recheck the exact decision and hold any drift, lock, link or uncertain outcome. No directory is eligible. After complete application the calculated residual is 90,870 build files and 5,286,344,433 logical bytes outside scratch. WI041 owns actual results. A trusted matching copy can replace a duplicate. Retired build outputs may require isolated rebuilding. Exact recovery of all historical JARs is unproven. Preserve historical manifests and failed trial records.
