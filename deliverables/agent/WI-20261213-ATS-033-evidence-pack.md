# Evidence Pack: WI-20261213-ATS-033

## Summary
2026-12-13 KST · re · Windows local synthetic, main 0d2299e with pre-existing shared changes. Prepared a separately pinned, unarmed evening worker for the corrected WI029 B2 JAR.

## Scope / DoD check
- [x] Confirm the WI047/03 worker, signer and preflight and the exact WI029 inventory before reproduction. Refuse missing, conflicting, extra, aliased and changed inputs.
- [x] Update only the JAR digest in the worker observation module, derived module custody and the worker digest in the preflight. Preserve signer, schedule, locks, authority and original artifacts.
- [x] Verify worker-only simulation and inspect PC dependencies. No signing, real schedule, external network, live data, private input, package deployment, Git mutation or customer effects.

## References
[Handoff and injection list](WI-20261213-ATS-033-handoff.md) under `.claude/config/context-injection-rules.json`, role re. [REQ004](../user/REQ-20261213-ATS-004.md), [Korean summary](../user/WI-20261213-ATS-033-summary.md).

| Tier | Documents used |
|---|---|
| 0 | Core principles, development and documentation standards, glossary in docs/standards |
| 1 | Security, access and quality policies in docs/policies |
| 2 | docs/index.md, evidence-pack standard, eval report template, [baseline](WI-20261212-ATS-047-evidence-pack.md), [PC transport](WI-20261213-ATS-003-evidence-pack.md), [WI029](WI-20261213-ATS-029-evidence-pack.md), [WI030](WI-20261213-ATS-030-evidence-pack.md) and [WI031](WI-20261213-ATS-031-evidence-pack.md) |

## Evidence pointers

Changes under [b2_evening](../../scripts/deployment/backup/b2_evening/) are [release_029.py](../../scripts/deployment/backup/b2_evening/release_029.py) and [test_release_029.py](../../scripts/deployment/backup/b2_evening/test_release_029.py), plus this evidence, summary and the WI033 paragraph in REQ004. Outputs remain local under `build/WI-20261213-ATS-033/`.

| Object | SHA-256 |
|---|---|
| release_029.py | 59f9d681a2a5486b0cc958c9c2745c41fad580adc85142fecbe2018a648446a1 |
| test_release_029.py | 58d488844631c1f1a79f13eb8cd97f64ddab23dc359b03f39dde9c615906d4df |
| WI029 SHA256SUMS | 6c576385fe333a59d43a96a49856732e620c1b41d1fa0f596c06b0393fb661f1 |
| WI029 JAR | bb81652fbfc09fecc6a142a6bc54742f1b8786a5f8506254b22c24e209eb42f2 |
| WI047/03 original worker | a3348a68091192c1f84d7e80eac0800fb3b2a929b547fd9c72f563eaa9f4a87a |
| WI047/03 original probe | cf9a5ddd9fd49136ba574e9fd984797e3101e2135974d19977fe5da2cb123459 |
| WI033 b2-daily.zip, 387216 bytes | cc63d83eb7a86b4d42e869f83500802a2d0ee67a743e9dad97c3c24672216032 |
| WI033 custody.json for 22 worker modules | babbd3d371e4a35aa72267f0193303da67aed5760fb5ad4b6248871d7896d064 |
| Both b2-witness.zip, 28853 bytes | 8a2cb23d20d8a37ce92d0aabc6d86f9a7bfd55f5e49e00af89d2406efac3b1cb |
| WI033 evening_host_check.py, 10280 bytes | 3c97c4bfa0008385b064c3406a48e633684c71f553f75829152e46ad86706985 |
| [Final qualification log](../../build/WI-20261213-ATS-033/qualification-2.log) | 19c017191febfd257bedb89dbcefade120806a64247aa66f1db506cb9a5669ca |

## Commands and tests

From the repository root, with pre-existing pinned outputs:

```powershell
$base = "scripts/deployment/backup/b2_evening"
python -I -B -S "$base/release_029.py"
python -I -B -S "$base/release_029.py" --check
python -I -B -S "$base/test_release_029.py" -v
```

The builder checks all 153 WI029 relative paths, exact directory and file inventory, per-file hashes, old archives and the historical pack routine. A byte-for-byte reconstruction validates the old worker before changing one anchored JAR_SHA assignment. The worker size is unchanged. A second independent output comparison verified 21 unchanged modules, the one changed line and regenerated custody. The host checker only accepts the new digest. Eight boundary observations matched the quiet-window policy.

[First attempt](../../build/WI-20261213-ATS-033/qualification-1.log) had four successful direct checks. The child reported 18 failures and nine errors among 42 after sharing the B1 fixture interpreter with the B2 worker. PATH_OWNERSHIP appeared where synthetic checks expected independent B2 fixture objects. The corrected test uses separate fresh fixture and worker processes as in WI047. It did not change the worker, signer, preflight or path-ownership logic. An exact inventory case was added. The final run passed **6/6 outer tests in 45.807 seconds**, including **42/42 nested synthetic worker cases in 43.097 seconds**, with no skips. Both child processes disallow network, shell and further process launch. The worker fixture exercises approval rejection, timing, storage proof replay, drift, locks, release evidence and seven synthetic captures. Child scratch directories were removed. No signer action ran.

## Risks / rollback

- Static inspection verified WI046 PC ZIP SHA-256 2253473e9fbfc42e5c489957ab6950a1e3e8a4e3ccdd882779fed68c29f3e734, all four members and all nine source dependencies against its custody file. Neither those members nor source dependencies embedded the old JAR, worker or probe pins. [pc_runner](../../scripts/deployment/backup/b2_link/pc_runner.py) uses this PC digest. [signer_bridge](../../scripts/deployment/backup/b2_link/signer_bridge.py) still uses the identical signer. The worker's b1_cutover.py and b2_receipt.py are unchanged.
- [WI048 stages](../../scripts/deployment/backup/b2_evening_integration/stages.py), [transition preflight](../../scripts/deployment/backup/b1_transition/preflight.py), field staging/pack/probe tools and [successor plan](../../scripts/deployment/backup/successor/plan.py) still bind specific historical inputs. WI031 intentionally retains the old unarmed ZIP as opaque synthetic test data. Its rehearsal cannot qualify WI033. A separate matched set, authority, appointments, Linux preflight, PC transport, signed delivery and real storage/restore evidence remain before operational use. Do not substitute archives in historical bundles.
- Retain prior evidence and withhold the unarmed candidate if any check drifts. There is no operational state to revert.

