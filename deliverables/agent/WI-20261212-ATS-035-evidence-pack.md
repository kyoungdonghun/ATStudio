---
version: 1.0
last_updated: 2026-12-12
project: ATS
owner: qa
category: evidence-pack
status: complete
---
# WI-20261212-ATS-035 · Local Linux service-state controls

[REQ](../user/REQ-20261212-ATS-007.md) · [Handoff](WI-20261212-ATS-035-handoff.md) · [WI032](WI-20261212-ATS-032-evidence-pack.md) · [Summary](../user/WI-20261212-ATS-035-summary.md)

The revised probe distinguished an unused namespace from a running dummy unit
on real systemd. Both disposable VMs correctly withheld overall readiness.

## Scope and source

2026-12-12 KST. QA used Windows Python 3.14.3 in the shared working tree of
`main` at `0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81`. The Python probe and
ZIP were identified by content. The ZIP was only copied and hashed in the
isolated guest. No worker, application, database or backup ran.

| Pinned input | SHA-256 |
| --- | --- |
| [WI032 original probe](../../build/WI-20261212-ATS-035/probe-original.py) | `0d502ffe98afd49f873a16d546de59a11f7063c9b661bf9d51804863b06f75df` |
| [WI032 revised probe](../../scripts/deployment/backup/b2_rehearsal/host_check.py) | `e3b5ab55978a539dbd0edce137b4a8912a88fc93e16d0fe0fada8b9c62748634` |
| [WI031 ZIP](../../build/WI-20261212-ATS-031/b2-daily.zip) | `4e85baae1a2bb4514bae14b449ce04f913b3986e8440e51611f5469004be472b` |
| Ubuntu Noble public cloud image | `04e8f2461a16a44e78a370284471f29616cdd9baf1893df25807b71f985b6c94` |
| Generic kernel | `41ba36d860aa0b0cd995f4ca8856d80249b244577e704929b55be13fbd1ebd2f` |
| Generic initrd | `bf276ffc12872256080890698b42db0dc9c5a469c896d8b59af6bc4e723cd186` |
| QEMU executable | `47d57a6072e0bb3bd98f87926eb129eb1736dfe818c67b3b81ef7ce4edd0b3cd` |

## Injected references

QA, supplemental regression test. Routing follows AGENTS.md and
`.claude/config/context-injection-rules.json`.

| Tier | References and purpose |
| --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md for scope, code, evidence and terminology |
| 1 | docs/policies/{quality-gates,security-policy}.md for verification and data limits |
| 2 | docs/index.md, linked REQ and WI032, WI-20261212-ATS-{001,020,021,024,028,029,030,031} for elapsed timer, release and pilot constraints. scripts/deployment/backup/{b2_native,successor,full_restore_prep}, scripts/deployment/b2_nginx.py and WI031 ZIP for the rehearsal boundary |
| 2 | [Previous Ubuntu lab · public summary](../../docs/registry/git-checkpoint-20261223.md#december-6-and-7-recovery-inputs), build/WI-20261207-ATS-005/{qa_vm_boot.py,qa-ubuntu-image.json} for public image and tool pins only. Prior guest disks and cases were excluded |

## Commands and evidence

From the repository root. The local harness requires the existing pinned
Noble inputs and pycdlib under `%TEMP%/atstudio-wi005-ubuntu` and the existing
QEMU folder under `%TEMP%/atstudio-wi010-qemu/bin`. A fresh two-digit attempt
number is required for a new run. The harness refuses to overwrite a previous
attempt. The snapshot uses a single emulated CPU, 1536 MiB RAM, no display,
no NIC and a 240-second initial or 360-second expanded guest limit. Only the fixed public disk uses
`snapshot=on`. The seed CD is read-only.

```powershell
python -I -B -m unittest discover -s scripts/deployment/backup/b2_rehearsal -p test_host_check.py -v
python -I -B build/WI-20261212-ATS-035/check.py 01
python -I -B build/WI-20261212-ATS-035/verify.py 01
python -I -B build/WI-20261212-ATS-035/check02.py 02
python -I -B build/WI-20261212-ATS-035/confirm.py 02
```

Original Windows synthetic regression tests passed 13 of 13 in 0.047 seconds, with
zero failures or skips. These included mocked queued-job and malformed-state
checks. The separate guest uses genuine systemctl against synthetic units.

## Attempt 01 · Original expectations failed

[Launcher](../../build/WI-20261212-ATS-035/check.py) and
[guest](../../build/WI-20261212-ATS-035/guest.py) generated
[receipt 01](../../build/WI-20261212-ATS-035/01/result.json), SHA-256
`ca2c31b40a22617709e6aef3fddf25d00dda5c1147350fc5561a4965f96e0245`.
The original launcher now rejects the revised probe pin before boot. Preserve
this attempt. The historical verifier deliberately retains its original expectations.

Ubuntu Noble, systemd 255.4-1ubuntu8.18 and Python 3.12.3 reached poweroff in
203.9 seconds with QEMU exit 0. The guest saw loopback only. The console
contained a warning marker. No text was exported or retained for diagnosis.
The guest reported all cases and the host found no residual seed or overlay.
The six input digests matched before and after execution.

* Both dummy pilot roles ran as separate sleep processes. The elapsed, active
  timer had an empty NextElapseUSecRealtime. The two loaded inactive services
  had zero main and control processes and empty Job fields. The probe accepted
  this service state. It rejected the running dummy cache and, independently,
  a waiting timer with a 2098 event. The timer target was a separate no-op.
* Missing ZIP and absent units blocked. Changing one byte in the guest ZIP
  failed the digest check. The original ZIP matched. The interrupted scenario
  added both PILOT_RUNNING and BACKUP_IDLE after stopping the dummy DB role
  with the future timer still present.
* Baseline CLI returned exit 2 and ready false for TOOLS, CONTROLLERS, MEMORY,
  DISK and LAB_UNUSED. The receipt verifier failed its assumption that
  controllers and the unused namespace would both pass on a fresh guest.
  Reported both discrepancies to MA and WI032. The second run isolates these
  two decisions.

## Attempt 02 · Native diagnosis and revised probe

The [revised launcher](../../build/WI-20261212-ATS-035/check02.py) and
[guest controls](../../build/WI-20261212-ATS-035/guest02.py) generated
[receipt 02](../../build/WI-20261212-ATS-035/02/result.json), SHA-256
`0a678d98945e4cd7add8435f5bccb827e3e6aa5e757633edf27c4400916cc973`.
The receipt includes harness and seed digests. The guest used the same pinned public
image, kernel, initrd, emulator and WI031 archive. The WI032 owner supplied the
revised probe. QA modified only this WI's local harness and reports.

* The original empty pattern query returned exit 1 from list-unit-files,
  zero rows and zero stderr bytes. The corresponding list-units --all returned
  exit 0 and zero rows. A strict successful-exit check explained the LAB_UNUSED
  hold. Adding basic.target returned exit 0 and one static file row in either
  argument order. No unsuccessful call needed to be accepted.
* Both lab paths were absent throughout. With basic.target included, the
  counts below were measured directly. The revised probe used the anchor
  only for list-unit-files. During the file-only stage the harness measured
  the two listings without calling the combined predicate.

| Synthetic unit state | Unit file rows | Loaded unit rows | Revised lab_unused |
| --- | ---: | ---: | --- |
| Absent | 1 | 1 | true |
| File only | 2 | 1 | Unsampled |
| Dummy sleep running | 2 | 2 | false |
| Stopped and file removed | 1 | 1 | true |

* Of the four required controllers, root exposed cpu, io, memory and pids.
  Initially system.slice exposed memory and pids. Running a disposable sleep
  unit with IOWeight=50, CPUQuota=50%, MemoryHigh=64M and TasksMax=16 exposed
  all four in system.slice. The probe's controller check went false, true,
  false across start and removal. The respective file modes remained 0200
  for memory.reclaim, 0444 for memory.events and memory.swap.current, and
  0644 for memory.max. This establishes visibility only. No pressure, reclaim
  or enforcement test was performed.
* The repeated missing, altered, valid, elapsed, busy, future and interrupted
  controls behaved as in attempt 01 except the empty namespace now passed.
  Baseline systemd, pilot_running, backup_idle and lab_unused were true.
  With the limited dummy removed, controllers and memory were false.
  CLI exit 2 with ready false retained TOOLS, CONTROLLERS, MEMORY and DISK.
* The second VM reached poweroff in 201.5 seconds, QEMU exit 0. Loopback
  only, same systemd and Python versions. A warning marker was present again.
  The launcher retained only categorized markers, a digest and selected
  guest results. All six input digests matched before and after. Both attempt
  folders held only the corresponding receipt after cleanup.
* The [comparison](../../build/WI-20261212-ATS-035/confirm.py) passed on both
  receipts, including 14 listing observations. The revised Windows suite
  passed 15 of 15 in 0.065 seconds. No failures or skips. The initial
  verifier assertion remains a failure for the original expectation.

## Limits, rollback and follow-up

No real VPS, account, secret, remote store, data, installation, network,
external send, cost or Git write. The actual B1 services, WI031 backup,
production schedule and restore remain untested here. A queued pending job
was simulated in the Windows suite. The guest exercised active and inactive
services and empty Job values. Confirm active controller availability on any
separately authorized target. Keep the read-only check conservative. A root
controller list alone cannot demonstrate effective service limits.

Withhold the local harness to retire this check. There is no running guest
or persistent guest state to roll back. Preserve both receipts, original
inputs and historical failures. WI035 has no downstream WI. The WI032 and
WI034 owners received the revised digest and native results.
