# Evidence Pack · WI-20261212-ATS-037

2026-12-12 KST · [REQ008](../user/REQ-20261212-ATS-008.md) · [Handoff](WI-20261212-ATS-037-handoff.md) · [Summary](../user/WI-20261212-ATS-037-summary.md)

## Scope and result

- [x] RE prepared a bounded B1 observation and tested synthetic controls locally on Windows 10.0.22631 with Python 3.14.3. Branch main at `0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81` had shared changes before this WI.
- [x] MA used the existing pinned operator and supplied only redacted aggregates. All 14 prior points were present. The December 11 receipt matched the released online state. No referenced file was missing or resized. The evidence cannot exclude all changes.
- [x] MA extended the WI to render a separate host check for the final [WI036 ZIP](WI-20261212-ATS-036-handoff.md) and the observed versioned tool. The host result remains **HOLD** on ARCHIVE.
- [x] Kept B1 running, its timer elapsed, the PC monitor disabled and the prior artifacts intact. No deployment, archive staging, credential export, new capture, application request, payment, mail, data modification, Git mutation or cleanup of historical records.

## Reference documents

The handoff uses `.claude/config/context-injection-rules.json` for re, required tier 0, with these WI-specific inputs.

| Tier | Pointers and purpose |
| --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md for scope, code, evidence and terminology |
| 1 | docs/policies/{security-policy,quality-gates}.md for minimal disclosure and verification |
| 2 | docs/index.md, REQ008 and WI-20261212-ATS-{001,020,021,024,028,029,030,031,032,033,034,035} evidence for existing receipts and deployment limits. scripts/deployment/backup/{b2_native,b2_rehearsal,successor,daily_native} and WI031 archive for provenance. [December 6 deployment · public summary](../../docs/registry/git-checkpoint-20261223.md#december-6-and-7-recovery-inputs) for actual B1 bindings |

## Native observations supplied by MA

All times below are KST on December 12. These are point-in-time observations of the existing pilot and internal repository.

| Time | Read-only result |
| --- | --- |
| 22:39:57 | [Unchanged WI001 witness](WI-20261212-ATS-001-evidence-pack.md) SHA-256 `d665397a682f1797ef508d9bdf22b2ca84690b84235320e10819ca331ead6a61` matched 7 original and 7 daily snapshots, 14 total and zero extras. 635 objects held 10,334,361,463 bytes. Worker last result successful, timer active without a future event. MA also found the PC task disabled. |
| 22:40:20 | [Corrected WI032](WI-20261212-ATS-032-evidence-pack.md) via stdin held ARCHIVE and TOOLS. No worker ZIP was staged on the VPS. |
| 22:41:16 | MA confirmed the existing WI001-bound executable is outside the two default search locations. The checked versioned executable has one link and trusted ownership. |
| 22:44:13 | [B1 observation](../../build/WI-20261212-ATS-037/observe_b1.py) exited 0 with stable samples and no holds. Application and database processes matched their bound invocations. Both this observation and WI001 found the operations lock free, mailbox matched, continuity empty and zero open capture states. |
| 22:47:49 | MA ran the [WI037 derivative](../../build/WI-20261212-ATS-037/host_check.py) through reviewed stdin. It exited 2 with ready false. Twelve individual checks passed, including TOOLS. The sole blocker was ARCHIVE because staging was outside this observation. |

The [last-capture check](../../build/WI-20261212-ATS-037/observe_b1.py#L97) matched seven spool file digests from WI001 and the final COMPLETE projection against the current released state and repository. It recomputed SHA-256 over the ASCII compact JSON array of 14 sorted, distinct, full lowercase IDs. MA confirmed consistency with the earlier storage observation. Neither raw IDs nor the resulting commitment are recorded here. Recompute at cutover. The last verified capture started **2026-12-11 03:00:06.962432 KST**. A verified release does not establish a successful restore.

| Root | Recorded media files / bytes | Current files / bytes | Missing / different size | Later mtime / ctime |
| --- | --- | --- | --- | --- |
| Public | 423 / 10,332,046,007 | 423 / 10,332,046,007 | 0 / 0 | 0 / 0 |
| Private | 0 / 0 | 1 / 118 | 0 / 0 | 0 / 0 |

The single private item outside the referenced-media manifest was the continuity owner marker. The [comparison](../../build/WI-20261212-ATS-037/observe_b1.py#L148) used local manifest bytes bound by the prior verified content-manifest digest and two metadata scans. No media content was read for this comparison. Unreferenced historical files, omitted deletions, equal-size changes or restored metadata may escape detection.

The [SQL observer](../../build/WI-20261212-ATS-037/observe_b1.py#L186) used the existing local socket, checked defaults path and pinned MySQL client. Separate read-only transactions used a two-second metadata lock wait, three-second SELECT limit and rollback. All 43 expected InnoDB tables matched. Counts were 967 journal rows, 0 unfinished, 0 audio pending, 212 tracks, 36 users and 5 download rows. The [time query](../../build/WI-20261212-ATS-037/observe_b1.py#L171) counted zero surviving rows at or after the capture second across 40 tables using either KST or UTC wall time. It uses the later of created and updated times where both exist, otherwise the recorded creation, agreement or download time. Three join tables lack those timestamps. DATETIME has no zone. Deleted rows, other clocks, changes that preserve times and differences between samples remain possible. No historical dump or database rows were exported or compared.

Available memory measured 6,993,223,680 bytes. The /var/lib filesystem showed 81,162,268,672 available bytes of 102,888,095,744 total. These observations reserve no capacity and establish no billing outcome.

## Evidence pointers and tests

| Local artifact | SHA-256 |
| --- | --- |
| [B1 probe, 15,571 bytes](../../build/WI-20261212-ATS-037/observe_b1.py) | `fbdd78865214d661b2c7f7b2da38a5392cf4bbbb16cab72ed454e9b61873840d` |
| [Probe tests](../../build/WI-20261212-ATS-037/test_observe_b1.py) | `4c2946dc0639f627222db11ff3f2088d10e45b3d2194054925261fb57a7a3af5` |
| [Existing December 6 ZIP](../../build/WI-20261206-ATS-006/backup-candidate.zip) | `be9994bc8b230c445bdb5472ec7420ef30180267a051bbcaf762e3ff85e47703` |
| [Existing December 6 B1 JAR](../../build/WI-20261206-ATS-006/pilot-final.jar) | `d467986d176b78d8eec14994dac578ef93b07bce4cb3b9c59c9a9336c6998bb3` |
| [Unchanged WI032 check](../../scripts/deployment/backup/b2_rehearsal/host_check.py) | `e3b5ab55978a539dbd0edce137b4a8912a88fc93e16d0fe0fada8b9c62748634` |
| [WI036 final ZIP, 385,271 bytes](../../build/WI-20261212-ATS-036/b2-daily.zip) | `4e77edeeb526595852f04a57c2a695a18a208262dc4769a7219adc49aced1cb4` |
| [Renderer](../../scripts/deployment/backup/b2_preflight/render.py) | `393b6b4319f0b2b91548a509132dd1db29c5875ee4ada780ba8361dbffe8e816` |
| [Renderer tests](../../scripts/deployment/backup/b2_preflight/test_render.py) | `bf1aa48f338e02e8e9a2170240c76143f8ffaf2a6a6dcaae4df74627a68dc506` |
| [Rendered host check, 10,072 bytes](../../build/WI-20261212-ATS-037/host_check.py) | `37f60abf7d6ceb877441816737280d3cc36a9b627abdab355855fe720edb963d` |

Run from the repository root with the named ignored local artifacts present.

```powershell
python -I -B -m unittest discover -s build/WI-20261212-ATS-037 -p test_observe_b1.py -v
python -I -B -m unittest discover -s scripts/deployment/backup/b2_preflight -p test_render.py -v
python -I -B scripts/deployment/backup/b2_preflight/render.py --check
python -I -B -m unittest discover -s scripts/deployment/backup/b2_rehearsal -p test_host_check.py -q
```

The B1 suite passed 16 of 16 with zero skips in 0.067 seconds following an initial 13 of 13. The checks covered the existing JAR schema and archive custody, exact commitment bytes, missing and duplicate points, malformed and stale receipts, local manifest drift, file types and devices, time counts against disposable in-memory rows, query limits, pending work, timeout, redaction and platform refusal. Socket creation and process execution were mocked. A Windows source inventory used an unsupported ripgrep path glob, then used explicit file paths and include filters. No operational trial was retried by RE.

The renderer suite passed 7 of 7 in 0.091 seconds. The unchanged WI032 controls passed 15 of 15 in 0.039 seconds. Neither suite had skips. A preliminary in-memory WI036 candidate changed during development. RE waited for final confirmation and checked the physical ZIP against the owner-provided size and digest before rendering. Running the renderer without `--check` created the local output once with exclusive creation. The check reproduced it byte for byte. Negative cases included source changes, prior or altered ZIP, existing output, wrong executable digest, missing or linked files and replacement. Temporary fixtures were removed.

The renderer pins the original probe and final worker ZIP. It replaces only the earlier restic search in the tool checks with the observed executable `/opt/atstudio-backup/bin/restic-0.19.1-wi069`, SHA-256 `20d4142678d0d95ec11a4759def1b73fd9190abc9ca19e4b62d067c0b387e639`. The tool must be regular, executable, root controlled, a single link, stable across the read and match the fixed digest. The derivative reads executable bytes without running it. All other inherited functions matched the source AST. The host CLI still requires `--archive /run/atstudio-b2-rehearsal-input/b2-daily.zip` and proof of the archive on the target. Local ZIP verification does not satisfy that condition.

## Limits and rollback

MA used an isolated system Python with bytecode disabled and a verified stdin loader. The new B1 probe accepts no additional arguments. Only the earlier WI001 witness read repository inventory. The service checks cover process identity and running state. No HTTP or playback check, live write, fresh content hash replay, end-to-end recovery, independent monitor delivery, service commissioning or new backup was tested. Preserve all historical points and recheck actual changes immediately before the separate pre-cutover backup. Withhold the derived tools to withdraw them. No host or application state needs rollback.
