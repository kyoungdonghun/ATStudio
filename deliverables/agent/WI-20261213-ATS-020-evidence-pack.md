# WI-20261213-ATS-020 · Offline Ubuntu unit verification

2026-12-13 KST · re · Windows, main at 0d2299e with prior local changes. [Handoff](WI-20261213-ATS-020-handoff.md) · [REQ003](../user/REQ-20261213-ATS-003.md) · [Summary](../user/WI-20261213-ATS-020-summary.md)

## Scope and injected references

- Tier 0 per re routing in .claude/config/context-injection-rules.json and handoff. Core principles, development standards, documentation standards and glossary under docs/standards.
- Tier 1 security-policy and quality-gates under docs/policies.
- Tier 2 docs/index.md, historical WI035 and WI049 Ubuntu checks from December 12, [WI004 attempt 02](WI-20261213-ATS-004-evidence-pack.md) and December 13 [WI009](WI-20261213-ATS-009-evidence-pack.md), [WI015](WI-20261213-ATS-015-evidence-pack.md), [WI016](WI-20261213-ATS-016-evidence-pack.md), [WI017](WI-20261213-ATS-017-evidence-pack.md), [WI019](WI-20261213-ATS-019-evidence-pack.md). See handoff for the full dependency chain.

## Inputs and method

Local [WI020 directory](../../build/WI-20261213-ATS-020/) contains check.py, guest02.py, verify.py, pins.json and six synthetic rendered units. Keep ignored build artifacts with the reviewed tree. No changes to product code, historical receipts or artifacts.

- [Launcher](../../build/WI-20261213-ATS-020/check.py) SHA-256 71b28e0799c88bd1cc99c9a15ec45b6d45a6f19ecab291bc0cd1d3a9d55b7d79 derives the controlled QEMU launcher from WI035 check02.py SHA-256 2dd913479fe14a75b8c1eb337096487c4afaa8de323fee3bcfe89a4c833a1226. It checks the original local QEMU binary, Noble image, kernel and initrd before and after the snapshot. One vCPU, 1536 MiB RAM, TCG snapshot, no NIC, no monitor, no visible console, SSH socket and daemon masked, no cloud-init SSH module. Only guest02.py and six generated definitions enter the read-only NoCloud seed as files.
- [Source pins](../../build/WI-20261213-ATS-020/pins.json) SHA-256 6422e3ad60e55fc8401b01295c679f57831597a7b925214ceb740f7f93b247d3. The five b2_field_host sources were independently compared to the same paths in WI019 lab.zip. The file worker and slice came from owner.definitions, DB and app roles from phases.definition with all allowed extra binds. The B1 worker and cache observer use unit_plan.render with test-only PIDs 110 and 220, documentation addresses, synthetic interpreter and dependency digests, actual adapter and entry digests. No passwords, signing keys, approval records, databases or media entered the guest.
- [Guest](../../build/WI-20261213-ATS-020/guest02.py) SHA-256 12abaaa13ee101a8c339ec8eb2364e1053e496222742c566e1d869f6ea121c69 invokes systemd-analyze verify --man=no once on the six paths under /run/wi020. It emits fixed events and sanitized diagnostics only. Unit files remain outside manager lookup directories.
- Original launch from repository root used `python -I -B build/WI-20261213-ATS-020/check.py 01`. This is a one-attempt launcher. Retain the attempt directory. Recheck with `python -I -B build/WI-20261213-ATS-020/check.py --verify` for current render identity and `python -I -B build/WI-20261213-ATS-020/verify.py` for guest events and negative controls. No subsequent boot required.

## Results

[Guest receipt](../../build/WI-20261213-ATS-020/01/result.json) SHA-256 d32f0254fe5e707851e9b99a00fe614cdf424458adb3e7da198a9367f219dff2. One boot through shutdown in 142.7 seconds, exit 0, no boot warning markers, no stderr and zero remaining temporary files. The guest confirmed loopback only, no host keys and both SSH units masked and inactive. All six guest hashes matched the local files and fresh render. Ubuntu systemd 255 returned 0 and zero diagnostics for all six in a single invocation. This duration is not a backup measurement.

Both read-only checks above passed. [Verifier](../../build/WI-20261213-ATS-020/verify.py) SHA-256 69d9ec7e4ef0e1d7f1d676498295ccf3deab913a39ccca7bf55d134f05a7e031 rejected all six in-memory changes: a missing input event, changed digest, failed verification command, extra input, unmasked SSH and nonzero diagnostic count.

## Limits and recovery

Parsing alone cannot establish actual availability of host executables, bind sources, device support, permissions, process identities, applied cgroup limits, B1 continuity, network isolation, effective storage access, successful upload or restore. Do not install the synthetic files. No host or VPS services were installed, started or modified. The snapshot is disposable and this task provides no operational authorization.
