# WI-20261213-ATS-051 | Offline synthetic rehearsal successor

[REQ006](../user/REQ-20261213-ATS-006.md) · [Handoff](WI-20261213-ATS-051-handoff.md) · [Summary](../user/WI-20261213-ATS-051-summary.md)

## Summary and scope

RE, 2026-12-13 KST. Local Windows Python 3.14.3, main at 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 with pre-existing changes. Built a separate WI051 synthetic rehearsal input and one-use field entry for the WI044 JAR. No transport, host check, activation, real data, scheduling, privilege change, Git write or service start.

- [x] [verify_b2_wi051.py](../../scripts/validation/verify_b2_wi051.py) lines 49–83 check the pinned WI046 release archive and all 153 manifest entries against WI045 frontend and WI044. Compared all 1,035 inner JAR members with WI031. Only UserService and the six named campaign classes differ in content. The B2 marker remains, without a FixedTrack221 class.
- [x] Lines 84–137 reconstruct the exact 14-member archive and compare each effective successor file to WI035-v8. Only the JAR and its cascading seals change inside the archive. The one-use owner additionally changes the WI name, private root and diagnostics. The eight other fixture members stay identical, including schema and inert b2-daily.zip (387216 bytes, SHA-256 a3348a68091192c1f84d7e80eac0800fb3b2a929b547fd9c72f563eaa9f4a87a). The frontend is checked for provenance, never installed or served.
- [x] Lines 140 onward redirect the successor regression inputs in memory, retaining the old v3 permission-failure reproduction. The offline audit hook denies sockets and child processes. No prior artifact is rewritten.

## Local evidence and reproducibility

The [WI031 verifier](../../scripts/validation/verify_b2_wi031.py), its reviewed packaging dependencies, WI031 lab.zip (c60d7ecd68b6af7cf15be2212bc562974033c1a218c73ec462ffc20e5c432332), WI035 field_v8.py (15771e0a07ddc0cd7ba84fcdb15f510ae122b69ab1b219eb5e9cde366222b870), WI044 reg/libs, WI045 frontend.sha256 and WI046 release.zip and SHA256SUMS must be available at their original local build paths. The verifier pins their contents. Ignored local build inputs are required even on a fresh checkout.

Run from the repository root with Windows Python. Run --build only when build/WI-20261213-ATS-051 does not exist. Files are created exclusively. Use --check for an existing build.

| Command | Local result |
|---|---|
| `python -I -S -B scripts/validation/verify_b2_wi051.py --build` | Created a distinct flat pair and the local offline/ verification tree |
| `python -I -S -B scripts/validation/verify_b2_wi051.py --check` | Recomputed identical bytes, 14 files, 9 fixture members, 4 unit definitions, 30 negative controls including truncation against the WI051 pin, 9 KST window probes |
| `python -I -S -B scripts/validation/verify_b2_wi051.py --tests` | 58 tests passed, 0 skipped, including simulated host controls |

After tightening the inherited negative control to use the new truncation pin, reran --check and --tests against unchanged outputs. The local verifier SHA-256 was af06619e5165d3bb8fdcffd3c3f0e37cbe833fc967ac96c0589bd2e90affe7ef.

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| build/WI-20261213-ATS-051/lab.zip | 71649439 | 7e9834d140dcf884fe381a067d0d4c23bc2f416f7e6e5a7a5bbb3ac917a83128 |
| build/WI-20261213-ATS-051/field_wi051.py | 59543 | 46cc5b8cc5d9cc80f7e56c12541fb3806243b80daaa27b42347ceca8d32a9fe8 |
| Nested app.jar | 70622940 | 39825b9c50787f6874ab4a4e826f9c499e97d6f290b194d1cb2d133d036bb876 |

## Owner boundary, recovery and WI047

Only MA may evaluate a separately authorized target. The field entry requires Linux root in the host mount namespace, trusted parents, a fresh root-owned 0700 /var/lib/atstudio-wi051 containing only root-owned 0600 single-link lab.zip, no pre-existing /run/atstudio-b2-rehearsal-input and all inherited shared lock, resource, pilot continuity, time and tool checks. Preserve previous WI035 files and claims. Do not upload offline/ or put the entry script in the target directory. Verify both hashes independently before use.

The pinned entry is read on stdin with `/usr/bin/python3.12 -I -B - MODE MYSQL MYSQLD JAVA PYTHON` using four distinct, independently verified lowercase SHA-256 values in TOOLS order. This field command requires site imports. Modes are check, run and inspect. Require READY with clean state and fresh evidence before considering one run. The supervisor reserves 1100 seconds. The KST boundary tests accepted 00:06:39, 04:00, 20:57:39 and 23:35:01, rejecting 00:06:40, 02:00, 20:57:40, 22:51 and 23:35. Actual guards decide eligibility at execution.

On uncertainty preserve claim.json, result.json and identities. Use inspect and reconcile cleanup, unused workspace, continuity, diagnostics, blocked wakes and any reset failures. Never retry an uncertain run or remove a claim to rearm. Rollback for this local WI is to withhold the new pair and retain prior evidence. Linux execution, current target fitness, real restoration, backup scheduling, frontend behavior and operational cutover remain outside this verification.

## Reference documents

Injected via the WI051 handoff under .claude/config/context-injection-rules.json, role re, release validation. Tier 0 covers core-principles, development-standards, documentation-standards and glossary. Tier 1 covers security-policy, quality-gates and access-control-policy. Tier 2 covers AGENTS.md, docs/index.md, React best practices, ADR-20261212-001, REQ003–006 and WI029/031/032/033/035/038/044/045/046 for predecessor evidence, trial boundaries and release provenance.
