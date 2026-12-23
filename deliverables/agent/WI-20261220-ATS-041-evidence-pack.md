# WI-20261220-ATS-041 · Independent Linux admission review

2026-12-20 KST · Windows · local main 2076274 plus working files · cr. [REQ](../user/REQ-20261220-ATS-014.md) · [Handoff](WI-20261220-ATS-041-handoff.md) · [Summary](../user/WI-20261220-ATS-041-summary.md)

## Summary and scope

- [x] Reproduced three false positives in the 12A local checks. Preserved original 11C release files and 12A archive.
- [x] Added stricter admission checks and negative cases. Updated the runbook for WI042 and the new WI043 package.

## Reference documents

The handoff injects Tier 0 core principles, development, documentation, glossary and frontend standards, Tier 1 quality gates, security, access and version policies, and Tier 2 docs/index.md, evaluation template and React references. Routing follows .claude/config/context-injection-rules.json for cr. Baselines are [packaging](WI-20261220-ATS-038-evidence-pack.md), [fixture](WI-20261220-ATS-039-evidence-pack.md) and [preflight](WI-20261220-ATS-040-evidence-pack.md).

## Evidence pointers

- [preflight.py](../../scripts/sales_isolation/preflight.py) lines 38–75. The old extracted-tree check trusted SHA256SUMS for both nginx files, web and SQL. It also ignored empty directories and could skip unreadable folders. The revision traverses the exact directory layout and compares release assets with the pinned 11C manifests plus seed. Verify the complete ZIP against the separately retained WI043 digest before extraction. The probe cannot authenticate its own code.
- Lines 78–145. Check permitted, ambient and effective capabilities, loopback flags and TCP state structure. Bound the cgroup walk, reject malformed paths, include visible ancestor memory.high alongside memory.max, and reject tmpfs or unknown scratch backing. Lines 147 onward include the FFmpeg MP3 encoder check.
- [README](../../scripts/sales_isolation/README.md) covers independent oversight, guest requirements, native nginx tests in the fixture, acceptance and hold conditions.

## Commands and tests

1. Before editing, extracted the WI038 ZIP with Python zipfile into a temporary directory. The unmodified probe accepted the clean tree, an added empty leftover directory and then modified restricted/nginx.conf with its matching new digest in SHA256SUMS. The old TCP parser accepted a malformed row with an unknown state. These were controlled local cases after extraction. No operational incident was observed or investigated.
2. `python -B scripts/sales_isolation/test_preflight.py -v` passed 11/11 on the final code. [Tests](../../scripts/sales_isolation/test_preflight.py) use copies of the pinned release and synthetic inputs for TCP, capability, mount and cgroup checks. The same three changed cases now fail.
3. `python -I -B scripts/sales_isolation/preflight.py` returned the expected HOLD and exit 1 on Windows.

## Risks and rollback

Guest process confinement, private mounts, overlay upper layer, host quotas, hidden cgroup limits, actual tool output, procfs layout, nginx and runtime behavior still require separate Linux acceptance. No provider calls, host service changes, production data, backup changes or deployments. If any check fails, withhold this rehearsal and review the tool or guest. WI043 owns final assembly and digest validation.
