# Evidence Pack · WI-20261212-ATS-039

2026-12-12 KST · qa-integ · local Windows, Python 3.14.3 · main at `0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81` with pre-existing shared changes.
[REQ008](../user/REQ-20261212-ATS-008.md) · [Handoff](WI-20261212-ATS-039-handoff.md) · [Korean summary](../user/WI-20261212-ATS-039-summary.md)

## Summary and scope

The unchanged WI036 publisher produced seven synthetic daily packets. The unchanged WI038 adapter verified and retained all seven and rejected contradictory evidence on direct comparison.

- [x] Verify the actual ZIP, 22 module pins, deterministic rebuild and WI037 host checker against both ZIPs.
- [x] Reconcile the 14 historical IDs, distinct B1 predecessor and seven new IDs. Exercise deadlines, missing data, signatures, sealed conflicts, substituted inventory, pending release, witness drift, late reading and a file-backed journal reopen.
- [x] Keep the implementation, live pilot, original archives and historical records unchanged. No network, private inputs, real DB, provider calls, installation, scheduling, mail, cost or Git writes in WI039.

## Injected references

Assignee qa-integ, local integration and independent review, under `.claude/config/context-injection-rules.json`. The handoff supplied Tier 0 and task-specific references.

| Tier | References and purpose |
| --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md for scope, conventions, evidence and terminology |
| 1 | docs/policies/{security-policy,quality-gates}.md for access and verification boundaries |
| 2 | docs/index.md, REQ008 and WI-20261212-ATS-{001,020,021,024,028,029,030,031,032,033,034,035} evidence pointers for prior pilot, target and rehearsal constraints |
| 2 | scripts/deployment/backup/{b2_native,b2_rehearsal,successor,daily_native}, [WI036](WI-20261212-ATS-036-evidence-pack.md), [WI037](WI-20261212-ATS-037-evidence-pack.md), [WI038](WI-20261212-ATS-038-evidence-pack.md) for the artifact and PC contracts. No frontend change. |

## Evidence pointers

The only implementation addition is [test_cutover_monitor.py](../../scripts/deployment/backup/b2_integration/test_cutover_monitor.py). The WI039 reports and a scoped REQ008 progress entry accompany it. The test checks input identities before running. The source and logs below identify this run.

| Input or output | SHA-256 |
| --- | --- |
| [WI031 archive](../../build/WI-20261212-ATS-031/b2-daily.zip) | `4e85baae1a2bb4514bae14b449ce04f913b3986e8440e51611f5469004be472b` |
| [WI032 source](../../scripts/deployment/backup/b2_rehearsal/host_check.py) | `e3b5ab55978a539dbd0edce137b4a8912a88fc93e16d0fe0fada8b9c62748634` |
| [WI036 archive, 385,271 bytes](../../build/WI-20261212-ATS-036/b2-daily.zip) | `4e77edeeb526595852f04a57c2a695a18a208262dc4769a7219adc49aced1cb4` |
| [WI036 fixture](../../scripts/deployment/backup/b2_cutover/test_cutover.py) | `1908b43a92f41cbe09e8a9235f1db7685320272bf3f8d097c5551e01e3e4add9` |
| [WI037 renderer](../../scripts/deployment/backup/b2_preflight/render.py) | `393b6b4319f0b2b91548a509132dd1db29c5875ee4ada780ba8361dbffe8e816` |
| [WI037 rendered check](../../build/WI-20261212-ATS-037/host_check.py) | `37f60abf7d6ceb877441816737280d3cc36a9b627abdab355855fe720edb963d` |
| [WI038 monitor](../../scripts/deployment/backup/b2_pc/adapter.py) | `211dbea2b37f4adce3c8eebc0e6594e9f43f7f21a65a4aaa2851f1ad0bfa8804` |
| [PC poller](../../scripts/deployment/backup/daily_windows.py) | `8aa6ac67cc03b1cb2912fc15c602b8ef99e944fc2dac1879c8667d9878784181` |
| [WI039 test](../../scripts/deployment/backup/b2_integration/test_cutover_monitor.py) | `9d4f307e8bb7b0b72b400584a8ff2f6780f18d973c9c06548fc66a70ee0fcc4a` |
| [WI039 final log](../../build/WI-20261212-ATS-039/final.log) | `16f2c9ebf017813b6b4473383ea1ad5df8f56e8b6d97cec6fbedb948b0c77db4` |

## Commands and tests

Run from the repository root with the pinned local artifacts available. The dedicated process uses standard-library unittest. The project test reporting conventions apply to this Python scope.

```powershell
python -I -B -S scripts/deployment/backup/b2_integration/test_cutover_monitor.py
```

The [first run](../../build/WI-20261212-ATS-039/first.log) selected Integration.test_seven_emitted_packets_to_pc and Integration.test_source_archive_and_preflight, both passed in 11.462 s. The [expanded matrix](../../build/WI-20261212-ATS-039/matrix.log) passed 10/10 in 17.774 s. With the final pin checks, invalid MAC and disk reopen added, the [final run](../../build/WI-20261212-ATS-039/final.log) passed **12/12 in 18.473 s**, zero failures, errors or skips. Counts overlap. There were no failed test runs. A concurrent digest read of final.log encountered the active writer and succeeded after process exit. Temporary files were removed, leaving only the three logs.

The [isolated child](../../scripts/deployment/backup/b2_integration/test_cutover_monitor.py#L57) uses WI036 one_off and adapted_test, suppressing the upstream unittest entry point only. Its imports are checked against the extracted physical package. The [parent](../../scripts/deployment/backup/b2_integration/test_cutover_monitor.py#L160) checks that the PC imports resolve to the checkout and never loads b2_job or b2_receipt. The pipe carries only losslessly encoded synthetic public bytes. Both ends use a fixed test-only key. No real delivery or enrollment exists. The upstream fixture simulates OS, provider, source services, storage and witness responses. It uses the actual dispatch, ledger and receipt code, with a synthetic capture backend for the seven successes and a simulated Java mailbox for adverse continuity and witness cases.

| Test group | Verified result |
| --- | --- |
| [Identity](../../scripts/deployment/backup/b2_integration/test_cutover_monitor.py#L211) | The WI037 render matched exactly. Each checker accepted its intended ZIP and rejected the other and an absent ZIP. WI037 also rejected same-length altered bytes. |
| [Calendar, backlog and disk reopen](../../scripts/deployment/backup/b2_integration/test_cutover_monitor.py#L238) | Seven simulated December 13–19 dates in KST. The server checked 15 through 21 prior IDs and ended with 22 distinct synthetic points. The PC checked all seven byte strings at 03:35, with no eighth date. One late poll read all seven. A separate SQLite connection reopened the file after day one and accepted the remaining six. |
| [Integrity and exhaustion](../../scripts/deployment/backup/b2_integration/test_cutover_monitor.py#L279) | Invalid MAC left no accepted slot. A valid retry succeeded an hour later with the original local alert preserved. One missing day exhausted eight attempts and left six verified with a hold. A different valid signature over changed publication time broke the server seal and failed direct PC comparison. Previously verified dates are not automatically refetched. |
| [Continuity and publication](../../scripts/deployment/backup/b2_integration/test_cutover_monitor.py#L316) | A same-count historical ID substitution consumed the opportunity without reaching capture. Pending release and witness drift each produced signed failures and blocked the next day. The server published at 03:30:00 but withheld at 03:30:01. The PC also rejected a separately signed one-second-late packet. |

## Risks, rollback and follow-up

MA's [WI037 host observation](WI-20261212-ATS-037-evidence-pack.md) at 22:47:49 KST returned 2 on ARCHIVE alone. Local verification cannot satisfy that host gate. MA observed 14 real points. The extra B1 capture and all seven B2 captures above are synthetic. The [old pilot preparer](../../scripts/deployment/backup/pilot_native/prepare.py#L222) expects six points, a [different release](../../scripts/deployment/backup/pilot_native/prepare.py#L32) and the [historical approval and cost contract](../../scripts/deployment/backup/online_capture.py#L159). WI036 consumes future verified B1 evidence and does not supply a commissioned B1 capture command.

An independent witness still needs custody, an independently maintained exclusion ledger, signed prefix replay and a verified delivery channel. A PC receiving backup packets does not implement that role. The [existing witness workflow](../../scripts/deployment/backup/b2_native/README.md#separate-erasure-witness) requires a separate Linux host. Actual clock alignment, release, current data reconciliation, pricing and authority, native isolation, post-run inventory, restore, PC ACL and credentials, HTTPS transport, scheduler and alert delivery remain unverified here. No deployment decision follows. Preserve evidence and withhold the local candidate on discrepancies. There is no host change to reverse. [WI040](WI-20261212-ATS-040-handoff.md) evaluates timing separately.
