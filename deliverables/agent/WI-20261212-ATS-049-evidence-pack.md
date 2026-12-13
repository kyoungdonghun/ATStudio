---
version: 1.0
last_updated: 2026-12-13
project: PRJ-ATS-001
owner: re
category: evidence-pack
status: stable
related_wi: WI-20261212-ATS-049
---

# WI-20261212-ATS-049 · Isolated Linux evening regression

[Handoff](WI-20261212-ATS-049-handoff.md) · [REQ010](../user/REQ-20261212-ATS-010.md) · [Summary](../user/WI-20261212-ATS-049-summary.md)

## Change summary and scope

December 12–13, 2026 KST · re · Windows Python 3.14.3, Ubuntu Noble QEMU guest · main `0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81` with pre-existing shared changes.

The sole new build area is [WI049](../../build/WI-20261212-ATS-049/). The harness reuses WI044 and the pinned WI035 launcher. The MA authorized sequential offline checks of the initial worker and the final WI047/03 worker. Intermediate WI047/02 was superseded before its own guest run. WI049/02 denotes the second guest, which uses WI047/03.

- [x] Matched the WI035 and WI044 harness hashes and the supplied archive pins before boot. Kept previous build directories and evidence intact.
- [x] Used QEMU TCG snapshot mode, one virtual CPU, 1,536 MiB, read-only seed, no NIC, no console UI and no running backup services. No real account, private control input, production data, cloud, mail, payment, service registration, operation on the host clock, Git write or dependency installation.
- [x] Verified the final worker's unarmed exit, witness controls, calendar, cross-process locking and blocking at the synthetic start deadline. Both guests powered off and left no snapshot or seed files.

## Reference documents

Context from the handoff under `.claude/config/context-injection-rules.json`, re, required tier 0. The handoff also supplied policy and test pointers.

| Tier | Inputs | Use |
| --- | --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope and evidence |
| 1 | docs/policies/{security-policy,quality-gates}.md | Redaction and regression boundaries |
| 2 | docs/index.md, REQ010, December 12 WI001, 020, 021, 024, 028–047, docs/standards/evidence-pack-standard.md, docs/policies/access-control-policy.md, docs/templates/eval-report-template.md | Previous review, references and logging |
| 2 | scripts/deployment/backup/{b2_native,b2_rehearsal,successor,daily_native,b1_final,b2_evening,b2_evening_pc}, WI036 and WI041–043 local artifacts, [WI044 evidence](WI-20261212-ATS-044-evidence-pack.md) | Harness and worker interfaces |

## Evidence pointers

The pinned WI035 check02.py digest is `2dd913479fe14a75b8c1eb337096487c4afaa8de323fee3bcfe89a4c833a1226`. The [reference receipt](../../build/WI-20261212-ATS-035/02/result.json) supplies the original QEMU, Ubuntu image, kernel and initrd pins. Each local receipt records those four public digests, three application input digests, the launcher, guest, seed and console digests. No raw boot transcript or key material is retained.

| Artifact | SHA-256 |
| --- | --- |
| [01 launcher](../../build/WI-20261212-ATS-049/check.py) | `23e0c140f98e49588ab4e15fc55f3f16f622a06eff49e4ed2d736f42bd87aae7` |
| [01 guest](../../build/WI-20261212-ATS-049/guest.py) | `e6c32421e17d4ba2af54f5e6aa8de8cf2bcc5a6cbc371d2da49cf2f9c2e7588a` |
| [01 verifier](../../build/WI-20261212-ATS-049/verify.py) | `e34ce88cc62a9c6d6b748852a53b51a7cf2707b4e69965881156278c702aa915` |
| [01 receipt](../../build/WI-20261212-ATS-049/01/result.json) | `c4ec0ca695f307087d6070ee7079dd5ce25d819d3bc8ed492175938cdd153c8d` |
| WI047 initial worker | `312641af98ad9bc198e4695a78e34e80dcac303f07ea5f3dd8179a9838ed1a55` |
| WI047 initial probe | `6b028b6be440e396f97662322e952b55efe549adf5624e0e419fc661d25b170d` |
| [02 launcher](../../build/WI-20261212-ATS-049/check02.py) | `a3c24bef5d7e0ee1c0327c4ccf5f0575a067ed794632792f60e4101a82f4aad1` |
| [02 guest](../../build/WI-20261212-ATS-049/guest02.py) | `f2b9109eeab0d7aac3c29da6397f5177c6f87aaa792343ffe4191d670f05a801` |
| [02 verifier](../../build/WI-20261212-ATS-049/verify02.py) | `9f695943f418df964a371341d8286c522d4735add84525e5ae48cb0f818eda99` |
| [02 receipt](../../build/WI-20261212-ATS-049/02/result.json) | `631f7faed8d226885d7a09ab9db9ea07181ce0a5ae4963b8528acfc3894d8099` |
| WI047/03 worker | `a3348a68091192c1f84d7e80eac0800fb3b2a929b547fd9c72f563eaa9f4a87a` |
| WI047/03 probe | `cf9a5ddd9fd49136ba574e9fd984797e3101e2135974d19977fe5da2cb123459` |
| WI047 signer, both attempts | `8a2cb23d20d8a37ce92d0aabc6d86f9a7bfd55f5e49e00af89d2406efac3b1cb` |

## Commands and results

Launch commands used the exclusive attempt directory once each. Rechecking an existing receipt requires only the corresponding verify command.

```powershell
python -I -B build/WI-20261212-ATS-049/check.py 01
python -I -B build/WI-20261212-ATS-049/verify.py 01
python -I -B build/WI-20261212-ATS-049/check02.py 02
python -I -B build/WI-20261212-ATS-049/verify02.py 02
```

### Attempt 01 · initial WI047

The guest ran on Python 3.12.3 for 301.4 seconds of host elapsed time. The verifier accepted all nine events, the unchanged input pins, zero stderr bytes and a clean poweroff. Only result.json remains. The full console contained WARNING and Failed markers. The cause cannot be determined from the filtered receipt. The independent unit verifier produced zero warning lines and returned 0.

The exact worker rejected missing activation with B2_HOLD. Archive membership, custody, missing and changed ZIP controls passed. The signer rejected the preparation reference before any issue. A temporary Ed25519 key and an empty synthetic exclusion ledger produced a valid witness at guest time 22:55 KST on December 29. Reissuance, wrong key and changed signature were rejected. All three unit files verified without installation and seven calendar expressions matched 14:00 UTC, 23:00 KST, from December 29 to January 4.

The readiness probe returned 2 with ready false. Blockers were TOOLS, CONTROLLERS, MEMORY, DISK, PILOT_RUNNING, BACKUP_IDLE and QUIET_WINDOW. The guest test environment lacks the intended pilot services and resources. Its readiness verdict says nothing about the VPS.

### Attempt 02 · final WI047/03

The second guest used the final ZIP and probe after the first guest exited. The worker and signer custody digests were `ffdadf2d44e2c84686a2b01d6f1a1f4f49c2aad35548b5300abc679f1ad515dc` and `c438d71466f50f6c5c887c05200a7444d876133de55640f757b00002e3ac7285`. Python 3.12.3 ran the synthetic suite. The guest lifecycle took 343.1 seconds under the 360-second harness timeout. This duration measures the VM test including boot and shutdown. No backup was timed.

The offline verifier accepted all 11 receipt events with LINUX_SYNTHETIC_COMPLETE and READINESS_HELD. All seven pinned inputs matched after shutdown. QEMU exited 0 with zero stderr bytes. The console contained a WARNING marker of unknown origin. The guest powered off and no QEMU process, temporary seed or snapshot remained. Only result.json was present in each attempt directory.

| Check | Observed in the final guest |
| --- | --- |
| Worker and signer | Exact manifests and 22 worker and six signer files. Missing and changed archives were rejected. Unarmed worker returned B2_HOLD, exit 2. The preparation reference produced WITNESS_HOLD without an issued file. The December 13 fixture reference produced WITNESS_READY at guest time 22:56 KST. Worker signature verification passed. Reissue, a changed public-key pin and a changed signature were blocked. |
| Calendar | Three rendered files passed systemd-analyze verify, zero warning lines. Seven 23:00 KST calendar entries matched 14:00 UTC from December 29 through January 4. No persistent timer or installation stanza. |
| Exclusion ledger | With a parent POSIX lockf exclusive lock, a forked reader using the actual read_ledger failed with BlockingIOError. After closing the descriptor the same synthetic header was readable. |
| Lock ownership | A forked process failed to take either flock on three probes under the real gate. These were before and after creating capture-call.json, then under the reacquired gate with a nested owner. The parent could reacquire both locks after leaving the first scope. |
| Time boundary | run_owned rejected exactly 60 seconds of synthetic monotonic time while the wall clock still read 23:00:59.999. Separately, attach_v2 checked schedule.window before and after the durable call marker. Advancing the injected timestamp to 23:01:00 blocked the backend. Zero captures, a retained claim, call marker and HOLD, no result, and an unresolved ledger on rescan. |
| Readiness | Same seven blockers as attempt 01. The final archive passed its check. |

The gate tests use scratch data under the isolated guest's run directory. The launch test replaces the input provider and monitor. The attachment test supplies synthetic services and authority validation, a simulated backend and an injected time callback. It uses real kernel locks and worker claim, window, hold and gate code. It does not execute an armed scheduler through publication. WI047 owns the separate synthetic observation-to-publication checks.

## Risks and rollback

The guest-only RTC starts at 2026-12-29 13:51 UTC with clock=vm. An independent-host identifier and keys are synthetic, with signer and verifier in one temporary guest. No live key distribution, external custody, production authorization, activated timer, actual backup or restoration was established. The snapshot is disposable. Retain receipts, input archives and harnesses as historical evidence. Any later authorized rehearsal requires a fresh attempt directory.
