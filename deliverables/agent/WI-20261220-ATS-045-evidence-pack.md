# WI-20261220-ATS-045 — Linux supervisor

2026-12-20 KST. Windows host, main 2076274 plus working tree. qa-integ.

## Scope and references

[REQ 015](../user/REQ-20261220-ATS-015.md) · [Handoff](WI-20261220-ATS-045-handoff.md) · [Summary](../user/WI-20261220-ATS-045-summary.md).
The handoff injects Tier 0 core, development, documentation, glossary and frontend standards, Tier 1 quality, security, access and versioning policies, Tier 2 index, evaluation template and React references. The controller follows the synthetic transient service pattern of WI-20261219-ATS-010.

## Local checks

- [Controller](../../build/WI-20261220-ATS-045/host.py) is a private build artifact. Substitute the reviewed ZIP digest for ZIP_PIN in memory only. The MA supplies the ZIP through stdin. Verify the digest before creating scratch paths.
- Python compile succeeded. The first Windows import lacked pwd. Using mocks for Linux-only pwd, grp, privilege flags and stdin, trial rejected bad input with PIN before mkdtemp. The 12c1 ZIP hash fbe1bfd9975872fd37fa3281f7323314ff4fda8df27e45cd21d3bf85f564150f matched. Python zipfile found 20 entries, valid CRCs and no absolute paths, traversal components or symlinks.
- The child checks PID, network and mount namespaces, assigned numerical identity and mount device/inode pairs. Only synthetic data is eligible. CPU quota 140%, memory cap 3 GiB, runtime cap 300 seconds. The host checks available memory and disk, observes sampled memory and collects selected diagnostics.

## Risks and rollback

Local checks cannot establish Linux success. See WI-046 for MA execution evidence. The unique temporary unit must stop, its cgroup must disappear and the exact original scratch inode must match before removal. On interruption inspect the exact STAGE identity before cleanup or another attempt. No server actions by this reviewer.
