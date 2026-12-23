# WI-20261220-ATS-046 · Independent 12C review

2026-12-20 KST · cr · Windows main 2076274 with local changes. [Handoff](WI-20261220-ATS-046-handoff.md) · [REQ](../user/REQ-20261220-ATS-015.md) · [Summary](../user/WI-20261220-ATS-046-summary.md)

## Scope and references

- [x] Reviewed the supervisor and fixture compatibility, compared release assets and reconciled the MA trial with the expected outputs.
- Handoff Tier 0 core, development, documentation, glossary and frontend standards. Tier 1 security, quality, access and version policies. Tier 2 docs/index.md, evaluation template, React reference and WI041–043 evidence. Routing per .claude/config/context-injection-rules.json.

## Local evidence

- PowerShell Get-FileHash for build/WI-20261220-ATS-045/host.py matched FB5B3B18153A9B53ADA5EFEC99F61054F38E3C5D4204EF8EC3526B67B7860F5F before in-memory ZIP pin substitution. build/sales-isolation/ats-local-11c-20261220-12c1.zip matched FBE1BFD9975872FD37FA3281F7323314FF4FDA8DF27E45CD21D3BF85F564150F. Use 12c1 only. Compared ZipFile.OpenRead entries under bundle, restricted, schema and project.py to 12b using SHA256.HashData. No unmatched regular files.
- Read supervisor trial and generated entry, scripts/sales_isolation/preflight.py bind_identity and database_root, fixture.py database, rehearse and smoke. Verified mount device/inode transfer, empty private MySQL storage, JDK compiler module, UID and namespace checks, bounded transient unit, exit markers and identity-checked cleanup. No remaining blocking discrepancy identified in this scope.

## MA execution evidence

The reviewer had no VPS access. MA reported the initial local controller pin check held before transfer because the file changed. MA verified the separate mount properties, pinned the final controller and made one VPS attempt at 16:59 KST on Ubuntu, systemd 255, Java 17.0.20.1, MySQL 8.0.46 and nginx 1.24.0.

- ats12c-rtwd8r0t.service reported ISOLATED, prerequisites 3053 MiB memory and 66078 MiB temporary disk, proxy configuration and projection validated, TEST ONLY synthetic projection, proxy, member/admin, stream and download denial passed. RESULT 0 in 32.03 seconds, sampled maximum cgroup usage 1352314880 bytes, CLEAN.
- MA postcheck 16:59:59 reported inactive trial unit, no scratch or cgroup and no listeners on 18083 or 18084. Active MainPIDs unchanged for atstudio, atstudio-db, atstudio-b2-db and nginx. atstudio-b2-evening.timer active, SHA-256 16006bc8d6b58700889163e25c87618924139830e2fe5f10d84ce6faaf2f313a unchanged, last trigger Dec 19 at 23:00, no next realtime trigger and inactive service.

## Limits and rollback

Synthetic RESTRICTED TEST only. No production data migration, LIVE checkout, mail, browser acceptance, load capacity or renewed backup schedule inferred. Keep scheduling unchanged and track a separate follow-up. No trial resources reported left to roll back.
