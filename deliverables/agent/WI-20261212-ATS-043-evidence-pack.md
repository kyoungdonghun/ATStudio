# Evidence Pack · WI-20261212-ATS-043

2026-12-12 23:42 KST · RE on Windows, Python 3.14.3 · [REQ009](../user/REQ-20261212-ATS-009.md) · [Handoff](WI-20261212-ATS-043-handoff.md) · [Summary](../user/WI-20261212-ATS-043-summary.md)

## Result and scope

- [x] Prepared a local, unarmed B1 library for one future capture. A synthetic attachment produced a complete 14+1 handoff accepted by both WI036 and WI041. The independent review of a real transition remains open.
- [x] Tested missing, conflicting and failed cases, including previous ledger integrity, duplicate and lost acknowledgements, and explicit pre-seal recovery with retained evidence.
- [x] Checked source and ZIP custody. No previous ZIP, production code, ledger, Git index, service, private input, real member data or provider state changed. No external access, real backup, payment, mail, timer, deployment or additional dependency. No downstream WI listed in this handoff.

## References

The handoff used `.claude/config/context-injection-rules.json`, re, required tier 0, for synthetic reliability validation.

| Tier | Inputs and purpose |
| --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md for scope, implementation and reporting |
| 1 | docs/policies/{security-policy,quality-gates}.md for isolation and evidence |
| 2 | docs/index.md, REQ009 and WI-20261212-ATS-{001,020,021,024,028,029,030,031,032,033,034,035} for previous decisions. scripts/deployment/backup/{b2_native,b2_rehearsal,successor,daily_native,pilot_native,b2_cutover} and WI036–040 for source contracts. MA supplied the final WI041 hash for additional compatibility testing. |

## Identity and outputs

Branch main at `0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81` with shared changes. Source is in [b1_final](../../scripts/deployment/backup/b1_final/README.md). The new reports and ignored local output are specific to WI043. The temporary fixture directories were released.

| Artifact | SHA-256 |
| --- | --- |
| [B1 December 6 WI006](../../build/WI-20261206-ATS-006/backup-candidate.zip) | `be9994bc8b230c445bdb5472ec7420ef30180267a051bbcaf762e3ff85e47703` |
| [WI036 bridge source](../../build/WI-20261212-ATS-036/b2-daily.zip) | `4e77edeeb526595852f04a57c2a695a18a208262dc4769a7219adc49aced1cb4` |
| [WI041 evening consumer](../../build/WI-20261212-ATS-041/b2-daily.zip) | `4ef1e795b42f3cd3004352f4b7f3ccee143056e779c3f35e1a2cc93b55c72021` |
| [Builder](../../scripts/deployment/backup/b1_final/package.py) | `83e5a799cb9d3e618ef3989881cfd9200650934a6aea2001375d8b9b22130b2b` |
| [One-shot library](../../scripts/deployment/backup/b1_final/final_job.py) | `23e1843c87a1ec58da5543b8e4e4be30572b8b9d4fded5b606329a04ea6a3b9c` |
| [Approval and bridge rules](../../scripts/deployment/backup/b1_final/final_policy.py) | `480f749245e6331d3afb9983c74930a2380cf8a7dfeab6799cedd3f1d99869dd` |
| [Tests](../../scripts/deployment/backup/b1_final/test_final.py) | `5c3818363cd134d446c238fc867f7b5d0cdd9ec11c7e295fa10eb358e3e03101` |
| [WI043 ZIP](../../build/WI-20261212-ATS-043/b1-final.zip), 341,896 bytes | `3c7fa0860b9daa6b49cec949b73e22e02ea5248a8fb1cd730ab937ecd2fafa54` |
| WI043 custody.json, 20 Python files plus release evidence | `6642a88191e263dbbda7192b2d83f622ecba04b33b2743cb3ffa0e575e9b02e9` |

The builder checked each input archive SHA-256, exact membership and member hashes before adapting source. The December 6 release evidence and current tool pins were retained. The earlier pilot reference, fixed price and daily publication path cannot authorize a new run. Source, authority, service, budget, listing, machine, predecessor and release checks are in the library. The two legacy archives and the evening archive remain unchanged.

## Verification

```powershell
python -I -B scripts/deployment/backup/b1_final/test_final.py -v
python -I -B scripts/deployment/backup/b1_final/package.py --check
```

For first creation only, the same builder without `--check` used exclusive create. Rebuilding in memory reproduced all bytes and both hashes. The standalone command is important because the test temporarily imports the new archive before the existing fixture directory.

- Initial isolated import and three focused checks passed. The first nine-test suite had seven passes and two errors. A default argument captured the real clock while recovery approval used synthetic time. The orphan attempt surfaced a missing claim path. The recovery test now passes its clock explicitly and the library reports a fixed incomplete-ledger code. Both targeted retests passed. Three additional controls passed before the final suite.
- Final run **12/12 passed in 8.533 seconds**, zero skips. Direct execution of every bundled Python module exited with code 2. Wrong input and custody pins failed. Missing fields, expired or preparation-only authority, an invalid route, stale observations, changed cost, inadequate headroom, conflicting history and an orphan attempt blocked progress.
- The actual ten-record assembler used a synthetic Linux-path fixture. A separate filesystem test drove the packaged `attach_v2`, mailbox protocol, online capture, content and inventory checks, release and causal ledger with fake database, service identity and in-memory repository. It compared the result through both WI036 and the exact WI041 ZIP's `b1_cutover.approved`. Both accepted the same synthetic 15 and rejected an altered result pin. No real B2 authority was issued.
- Wrong members, a reused ID, a failed transfer, identity drift, a lost release reply and an uncertain post-write listing blocked handoff. Re-entry did not retry the transfer. The simulated dump failure was separately reconciled once before sealing, preserved the hold and did not claim success or restoration. Socket and process launch were denied in the tests.

## Limits and rollback

[WI037](WI-20261212-ATS-037-evidence-pack.md) is prior MA observation evidence. This WI performed no fresh live inspection. Neither that prior inventory nor the test IDs can supply future authority. Before any real use independently re-establish the 14 full IDs, prior state and result, verified B1 release, host and service identity, capacity and applicable cost authorization. A 30-day 12-billion-byte price scenario is only an estimate. No actual charge, billing cap or real duration was established.

The harness substitutes native path and privilege checks, executable pins and clocks where required for Windows. It does not run the privileged entry function, cache watcher, Linux services, provider reads, external signing, native dump, restore or the full evening worker. A reviewed pre-import verifier and launcher, private controls, dedicated service confinement, independent cache supervision and a separately reviewed handoff are still required. No working CLI or auto-activation exists. Discard only the local candidate if superseded. Preserve all historical evidence, any future partial attempt and every failed claim. After any uncertain write, reconcile the exact outcome under separate authority before further action. No replay, cleanup or pruning is provided here.
