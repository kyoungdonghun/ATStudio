# Evidence Pack · WI-20261212-ATS-032

2026-12-12 KST · se · Windows Python 3.14.3 · main 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 with shared changes. [Handoff](WI-20261212-ATS-032-handoff.md) · [Approved local scope](../user/REQ-20261212-ATS-007.md) · [Summary](../user/WI-20261212-ATS-032-summary.md)

## Summary and scope

- [x] Prepared a read-only Linux prerequisite check for a future isolated synthetic lab alongside the running B1 pilot. The probe has no installation, arm, scheduler, privilege change, external request or backup operation.
- [x] Checked WI031 identity and rejection cases with disposable local fixtures. No live host, SDK client, credential, application, database, cloud service, spending or Git write.
- [x] Kept WI031 unchanged. Native prerequisites and actual containment remain unverified.

## Reference documents

Injected through the handoff under .claude/config/context-injection-rules.json for se, local backup tooling.

| Tier | Pointers and purpose |
| --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md for scope, code, reporting and terminology |
| 1 | docs/policies/{security-policy,quality-gates}.md for custody and quality |
| 2 | docs/index.md, REQ-20261212-ATS-007 and WI-20261212-ATS-{001,020,021,024,028,029,030,031} for pilot state and commissioning limits. scripts/deployment/backup/{b2_native,successor,full_restore_prep}, scripts/deployment/b2_nginx.py and WI031 ZIP. React pointer only, no UI work |

## Evidence pointers

| Local file | SHA-256 |
| --- | --- |
| [Probe](../../scripts/deployment/backup/b2_rehearsal/host_check.py) | `0d502ffe98afd49f873a16d546de59a11f7063c9b661bf9d51804863b06f75df` |
| [Synthetic tests](../../scripts/deployment/backup/b2_rehearsal/test_host_check.py) | `dca373dd79d3fc5e4238c16134a92e49b6dc129458d199321cc64d78fb6dd3a2` |
| [WI031 ZIP](../../build/WI-20261212-ATS-031/b2-daily.zip), 377,926 bytes before and after | `4e85baae1a2bb4514bae14b449ce04f913b3986e8440e51611f5469004be472b` |

- [Checks](../../scripts/deployment/backup/b2_rehearsal/host_check.py#L30) require the pinned ZIP as a single regular file. The CLI only accepts the literal argument pair `--archive /run/atstudio-b2-rehearsal-input/b2-daily.zip` under isolated system Python with bytecode disabled. The root-controlled input is separate from both unused lab paths under /run and /var/lib named atstudio-b2-rehearsal and the reserved atsb2rehearsal* unit prefix. No staging is included.
- [Capacity](../../scripts/deployment/backup/b2_rehearsal/host_check.py#L50) reuses the [small lab](../../scripts/deployment/backup/full_restore_prep/native_ops.py#L63) floor of 5 GiB available RAM, a 2 GiB image, 2 GiB write margin and the larger of 10 GiB or 20% disk reserve on /var/lib. Free inodes must cover 8,000 and the [worker's 10% floor](../../scripts/deployment/backup/backup_runtime.py#L296). The [95-minute guard](../../scripts/deployment/backup/full_restore_prep/plan.py#L148) blocks starts from 00:25 inclusive until 04:00 exclusive KST. These are preliminary small-fixture checks. Recalculate actual space, time and quotas before any run.
- [Host observations](../../scripts/deployment/backup/b2_rehearsal/host_check.py#L92) use fixed local systemctl queries with a three-second timeout each, isolated package origins without SDK imports, tool metadata, PID 1 name, memory and system.slice cgroup v2 controller files. The 255 manager baseline follows the [earlier synthetic lab](WI-20261204-ATS-003-evidence-pack.md). Check both B1 roles are running with distinct main processes and no control process. Require idle backup services, no pending job or replacement schedule, and no loaded B2 daily unit. The [WI001](WI-20261212-ATS-001-evidence-pack.md) elapsed B1 timer can remain active. No command lines, service environments, private inputs or app endpoints are read.
- [Output](../../scripts/deployment/backup/b2_rehearsal/host_check.py#L223) includes only kind B2_HOST_PREREQUISITES, ready and blocker codes. Exit 0 only means the sampled prerequisites passed. Exit 2 requires review. The CLI provides no simulated success switch.

## Commands and tests

From the repository root on Windows, using the project test reporting convention for this Python-only change.

```powershell
python -I -B -m unittest discover -s scripts/deployment/backup/b2_rehearsal -p test_host_check.py -v
Get-FileHash -Algorithm SHA256 -LiteralPath scripts/deployment/backup/b2_rehearsal/host_check.py,scripts/deployment/backup/b2_rehearsal/test_host_check.py,build/WI-20261212-ATS-031/b2-daily.zip
```

The final unittest run passed 13 of 13 in 0.042 seconds with zero failures and skips. Earlier 10- and 12-case runs passed before coverage expanded. The synthetic adapter replaced Linux metadata, systemctl responses, clock guard and dependencies. The suite exercised missing evidence, false or mistyped values, malformed state, service startup or loss, timer and job drift, pressure, time boundaries, missing reclaim, unsafe paths, collisions, errors and output redaction. It checked the real local ZIP before and after rejecting missing, truncated, oversized and single-byte-altered copies. The temporary directory was removed and its absence asserted. The initial PowerShell brace expression and ripgrep path glob used for source inventory failed and were replaced by explicit file filters.

## Risks, rollback and follow-up

No host was probed. Verify actual systemctl formatting, including empty Job and NextElapseUSecRealtime fields. Unknown values hold. Resolve restic outside /usr/bin or /usr/local/bin separately. Confirm actual Python imports, binary hashes, OpenFile descriptor handoff, cgroups, sandbox, network denial, lock ownership, effective limits, service health over time, watchdog and cleanup during separately authorized work. A snapshot does not reserve resources or prove isolation. Preserve historical claims, assets and watches. To withdraw this change, withhold the two new files. WI034 combines WI032 and WI033 locally.

## 2026-12-12 KST addendum · actual local systemd output

The [WI035 QA trial](WI-20261212-ATS-035-handoff.md) reopened WI032. The [first guest](../../build/WI-20261212-ATS-035/01/result.json) incorrectly reported LAB_UNUSED for an empty lab. The original synthetic adapter had assumed a successful empty response from both list commands. The [second guest](../../build/WI-20261212-ATS-035/02/result.json) reproduced an empty list-unit-files result with exit 1 and no stderr in 0.06 seconds. Empty list-units returned 0. This explains the initial hold and preserves the failed observation.

The [correction](../../scripts/deployment/backup/b2_rehearsal/host_check.py#L150) adds basic.target only to list-unit-files alongside the rehearsal pattern. It requires exactly one static basic.target line with an optional dash preset. Any missing, duplicate, additional or malformed line, command error or timeout still blocks. The independent runtime unit check, three-second timeouts and controller requirements are unchanged.

| SHA-256 | Original Windows set | Corrected set for WI034 |
| --- | --- | --- |
| host_check.py | `0d502ffe98afd49f873a16d546de59a11f7063c9b661bf9d51804863b06f75df` | `e3b5ab55978a539dbd0edce137b4a8912a88fc93e16d0fe0fada8b9c62748634` |
| test_host_check.py | `dca373dd79d3fc5e4238c16134a92e49b6dc129458d199321cc64d78fb6dd3a2` | `8d8d9b17193591170abe430348573eb80f2ab207e48b1f18078b170f897c5966` |

The same Windows test command above passed 15 of 15 in 0.051 seconds, including the new anchor and command-failure controls. The earlier count is historical. The [original probe](../../build/WI-20261212-ATS-035/probe-original.py) and WI031 ZIP retain their original hashes.

QA's disposable loopback-only Ubuntu 24.04 guest with Python 3.12.3 and systemd 255.4-1ubuntu8.18 confirmed a successful static entry in either pattern order. The file query found the additional installed fixture before its service started. The corrected probe reported the lab unused, occupied, then unused after cleanup. Dummy idle, busy and future-scheduled backup cases and empty Job and NextElapseUSecRealtime fields parsed as expected. The guest baseline **remained on hold** with TOOLS, CONTROLLERS, MEMORY and DISK. CPU and IO appeared in system.slice only while QA's limited fixture was active. This was local format testing, with no actual VPS access, worker commissioning or backup run.
