# Evidence Pack — WI-20261212-ATS-044

2026-12-12 KST · qa-integ · Windows Python 3.14.3, Ubuntu Noble offline QEMU guest Python 3.12.3 · main 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 with shared local changes. [Handoff](WI-20261212-ATS-044-handoff.md) · [REQ009](../user/REQ-20261212-ATS-009.md) · [Summary](../user/WI-20261212-ATS-044-summary.md)

## Summary and DoD

- [x] Ran the WI041 release bytes in a disposable guest with only loopback networking. Verified ZIP pins, negative startup and archive controls, independent signing code and worker verification, systemd unit parsing and calendar interpretation.
- [x] Reproduced a readiness HOLD on the limited synthetic guest. Preserved all existing evidence. No operational service activation, credential use, real data, repository access, provider request, host clock change, host installation, spending or Git write.
- [x] Verified a clean poweroff, unchanged public inputs and removal of the temporary seed and snapshot. The remaining receipt contains only selected evidence, counts and digests.

## Reference documents

Handoff context under .claude/config/context-injection-rules.json for qa-integ, isolated technical rehearsal.

| Tier | Pointers | Use |
| --- | --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope, script style, terminology and evidence |
| 1 | docs/policies/{security-policy,quality-gates}.md | Redaction, negative controls and rollback |
| 2 | docs/index.md, REQ009, December 12 WI001, 020, 021, 024 and 028–041 evidence | Prior backup review, pinned guest inputs, timing and release boundaries |
| 2 | scripts/deployment/backup/{b2_native,b2_rehearsal,successor,daily_native,b2_evening}, [WI035 launcher](../../build/WI-20261212-ATS-035/check02.py), [guest reference](../../build/WI-20261212-ATS-035/guest02.py), [WI041](WI-20261212-ATS-041-evidence-pack.md) | Synthetic VM, immutable artifacts, local acceptance. No frontend change. |

## Evidence pointers

The MA specified the corrected evening_host_check.py in place of the initial host_check.py named by the handoff. The original local draft omitted the new protected evening interval. WI041 preserves its history and identifies the corrected probe.

| File | SHA-256 |
| --- | --- |
| WI035 check02.py | 2dd913479fe14a75b8c1eb337096487c4afaa8de323fee3bcfe89a4c833a1226 |
| [WI044 launcher](../../build/WI-20261212-ATS-044/check.py) | 9c702fc1f13ad43a7925d2f29cf7692ae9b14fa4a792f699c542ebbb820c0d0b |
| [WI044 guest](../../build/WI-20261212-ATS-044/guest.py) | 9a9351fed16eb94da0b001ea38e4857b4d4b953b2dfef92c70685769c28c3148 |
| [WI044 receipt verifier](../../build/WI-20261212-ATS-044/verify.py) | 8df1e61754c57425d99e03e99a34ecf6d288deb06f68a4bb6ebcb834840d89db |
| [Attempt 01 result](../../build/WI-20261212-ATS-044/01/result.json) | b3a116e62bc3950352bcce8f73a28063b0327f70b946d64b740feb80098a3d4a |
| WI041 worker ZIP | 4ef1e795b42f3cd3004352f4b7f3ccee143056e779c3f35e1a2cc93b55c72021 |
| WI041 signer ZIP | 8d8dc13a4344a523ba4e9510fc93c4b71ff36b7bba2d96c2a4c31d80bb841662 |
| WI041 evening_host_check.py | 5dd1d0707102417f4d81f042f2d27a8e75a9e8e07347c16afa3ccdf268ddabd3 |

The receipt also records the original four public QEMU, Ubuntu, kernel and initrd digests. All match [WI035 attempt 02](../../build/WI-20261212-ATS-035/02/result.json). The guest-only RTC started at 2026-12-29 13:51 UTC using QEMU clock=vm. The image ran as a temporary snapshot with one emulated CPU, 1,536 MiB, no NIC or display and a read-only seed. The guest verifies the QEMU vendor, designated hostname, isolated root interpreter and loopback-only interface before executing.

## Commands and tests

The first command created attempt 01 using the existing WI035 pinned public inputs and ISO library. A new boot requires a fresh two-digit attempt ID. The second command verifies the completed receipt offline without another boot.

```powershell
python -I -B build/WI-20261212-ATS-044/check.py 01
python -I -B build/WI-20261212-ATS-044/verify.py 01
```

Attempt 01 ran for 267.3 s within the 360 s cap, QEMU exit 0, no timeout and zero stderr bytes. The full boot console contained a WARNING marker. Its cause is unknown because the launcher retains a digest and selected categories only. Systemd unit verification separately reported zero warnings. Seven input pins matched again after shutdown. Only result.json remains under 01. Receipt verification reported LINUX_SYNTHETIC_COMPLETE and READINESS_HELD.

| Guest observation | Result |
| --- | --- |
| Archive custody | Both manifests and 22 worker plus six signer module hashes matched. Missing and same-length altered worker ZIPs failed the preflight check. |
| Worker startup | The exact Linux entry at /usr/local/lib/atstudio-b2-daily/b2_job.py exited 2 with B2_HOLD and no stderr while unarmed. No activation file was provisioned. |
| Signer and public verification | At guest time 22:54 KST a fresh synthetic Ed25519 key and protected empty exclusion ledger produced WITNESS_READY. The actual worker verified the signature. Duplicate issuance, wrong public key pin and changed signature were rejected. |
| Unit verification | Actual systemd-analyze verify --man=no against three rendered unit files returned 0, with zero diagnostic lines. No files were submitted to the service manager. |
| Time expressions | Actual systemd-analyze calendar mapped all seven from December 29 through January 4 to 14:00 UTC on their respective dates, equal to 23:00 KST. No persistent timer or installation stanza. |
| Final CLI | Exit 2 with ready false. TOOLS, CONTROLLERS, MEMORY, DISK, PILOT_RUNNING, BACKUP_IDLE and QUIET_WINDOW blocked admission. The correct ZIP passed. |

## Risks and rollback

The signer and verifier shared one synthetic VM with a dummy source identity. This verifies Linux file checks and cryptographic compatibility within the fixture. Independent physical custody, real ledger freshness, protected delivery and PC behavior are separate. The seven calendar expressions were parsed without timer activation, service execution or real captures. The guest has no pilot installation or approved repository tools and has restricted resources. Its HOLD cannot diagnose the VPS. No independent release review, production approval or restore was performed. Keep the receipt and input digests. The VM is off and its guest-only key and storage were discarded with the snapshot. WI044 blocks no downstream WI.
