---
version: 1.0
last_updated: 2026-12-13
project: PRJ-ATS-001
owner: cr
category: evidence-pack
status: stable
related_wi: WI-20261212-ATS-045
---

# WI-20261212-ATS-045 · Independent B1 one-shot review

[Handoff](WI-20261212-ATS-045-handoff.md) · [REQ010](../user/REQ-20261212-ATS-010.md) · [Summary](../user/WI-20261212-ATS-045-summary.md) · [Original report](WI-20261212-ATS-043-evidence-pack.md)

## Change summary and scope

2026-12-12 to 2026-12-13 KST · cr · local Windows, Python 3.14.3, branch main at `0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81` with existing shared changes.

- [x] Reproduced acceptance of preparation references and lock and release drift using the original WI043 ZIP. Preserved that archive and all earlier records.
- [x] Kept both locks across observation, assembly, attachment, post-read and publication. Rechecked the ledger and release bytes before offering a private 14+1 handoff.
- [x] Rejected pre-December 13 preparation, non-ASCII and zero references. Dates and syntactic checks still require authenticated external approval.
- [x] Tested synthetic success, failure, conflict, expiry and duplicate attempts. No installation, activation, external access, production writes, payment, real data, real credentials, Git mutation or new dependency.

## Reference documents

Handoff injection from `.claude/config/context-injection-rules.json` for cr, required tiers 0 and 1. The pointers below identify the handoff context.

| Tier | References | Use |
| --- | --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope, implementation and evidence |
| 1 | docs/policies/{security-policy,quality-gates}.md | Confidentiality and verification |
| 2 | docs/index.md, REQ010, December 12 WI001, 020, 021, 024, 028–044, docs/standards/evidence-pack-standard.md, docs/policies/access-control-policy.md, docs/templates/eval-report-template.md | Review and reporting context |
| 2 | scripts/deployment/backup/{b2_native,b2_rehearsal,successor,daily_native,b1_final,b2_evening,b2_evening_pc}, WI036 and WI041–043 build directories | Source and comparison artifacts. MA additionally supplied WI047 pins for consumer checks. |

## Evidence pointers

All source changes are in [b1_final](../../scripts/deployment/backup/b1_final/README.md). The local archive is in the new build directory for this WI.

| File or archive | SHA-256 |
| --- | --- |
| December 6 WI006 backup-candidate.zip | `be9994bc8b230c445bdb5472ec7420ef30180267a051bbcaf762e3ff85e47703` |
| WI036 b2-daily.zip, source bridge | `4e77edeeb526595852f04a57c2a695a18a208262dc4769a7219adc49aced1cb4` |
| WI041 b2-daily.zip | `4ef1e795b42f3cd3004352f4b7f3ccee143056e779c3f35e1a2cc93b55c72021` |
| WI043 b1-final.zip, 341,896 bytes | `3c7fa0860b9daa6b49cec949b73e22e02ea5248a8fb1cd730ab937ecd2fafa54` |
| [package.py](../../scripts/deployment/backup/b1_final/package.py), exclusive new output and old pin | `b498074daaa0fc9a05d5b8f411ad3594924a1cb7a73c65f69f4ede5423508138` |
| [final_job.py](../../scripts/deployment/backup/b1_final/final_job.py), capture_once, bind_observation, run_once and assembly | `392e97058cb3b1fcc3d06ad8614affddba354529f33f2f6ff13f0b715aecc24b` |
| [final_policy.py](../../scripts/deployment/backup/b1_final/final_policy.py), authorize | `b700292cf6863038dc77fbe2f299c7d59db5c17dc55707f82f006574cd472d43` |
| [WI045 ZIP](../../build/WI-20261212-ATS-045/b1-final.zip), 343,486 bytes | `c27c4d2a90c55b4618f60484d16116e59db8569020cedbdc4fae6276e09d428d` |
| WI045 custody.json | `56f66dd84d148f8aae80d782de270110c650f382637ca588b6738bfcc5345c10` |
| WI047 initial b2-daily.zip | `312641af98ad9bc198e4695a78e34e80dcac303f07ea5f3dd8179a9838ed1a55` |
| WI047/02 b2-daily.zip | `ffed2aa3d5219d8adda3e125912551707f9e9c8bd5d6f4816fea202fcf8fd4c3` |
| WI047/03 b2-daily.zip, final comparison | `a3348a68091192c1f84d7e80eac0800fb3b2a929b547fd9c72f563eaa9f4a87a` |
| test_final.py, entry fixture, regressions and consumer checks | `5d3d728d07429f795fde9f13f1298ec2f7ae1a091bd95451c1992fd82443cc67` |
| README.md, local verification and authority boundary | `ef139cf5478184dcc7392dc31eb78fb38b5e0f3e78cb3185f57167f1296fdf7e` |

## Commands and results

```powershell
python -I -B scripts/deployment/backup/b1_final/package.py --check
python -I -B scripts/deployment/backup/b1_final/test_final.py -v
```

The original builder reproduced WI043 before edits. The revised builder ran once without `--check` for exclusive creation. The subsequent comparison verified identical bytes. The [README](../../scripts/deployment/backup/b1_final/README.md) includes a separate `--original` command for expected regression failures against the archived WI043 ZIP. [test_final.py](../../scripts/deployment/backup/b1_final/test_final.py) extracts the selected archive inside WI045 and rejects socket and process launches.

| Check | Original observations | Revised outcome |
| --- | --- | --- |
| Authority | REQ010/WI045, the same REQ with a later WI, and full-width digits passed | All three blocked. Calendar ordering, issuance, invalid dates and zero numbers tested. |
| Lock continuity | Two, zero, two, zero and zero locks at observation, assembly, post-read and both handoff writes | Both locks held at all five checkpoints. Config changes outside the listing digest and proof descriptors stop before the claim. |
| Lock file substitution | Both assembly and post-read substitutions allowed handoff | The first stops before the claim. The second preserves the existing completed result and prevents handoff. |
| Release drift | Replacement of release.json during storage lookup allowed stale evidence through | Re-read both release and verified receipt after storage. Drift prevented handoff. |
| Prior protections | Duplicate member, 60-second start boundary and authority expiry during final lookup already failed closed | Preserved these outcomes and the attempt on uncertainty. |

The first Windows entry fixture failed on its local runtime-proof path. The fixture maps that exact temporary directory while the separate Linux-path assembly test retains syntactic checks. The original failures above were then observed in the real ZIP. The first revised six-case run and the later five-case run passed. The saved candidate passed 22/22 with zero skips in 13.322 s including WI047 initial, followed by two successful handoff checks against WI047/02.

On December 13, the deterministic comparison passed again. The final isolated run passed **22/22 in 19.442 s**, zero skips, including WI047/03. The test compares the handoff validator from each pinned archive using the B1 protocol modules in the fixture. This result concerns the format and pin checks only. WI047 owns its execution and lock review, including risks of the earlier worker builds.

## Limits and rollback

The synthetic entry drives the actual run_once, input assembler, proof checks, attach_v2, NativeBackend.capture, online.execute, mailbox protocol, transfer verification, ledger and readback. Both the entry and lower-level fixture feed the original and evening b1_cutover.approved functions and reject a changed result pin. They do not authorize B2 or run its scheduler.

The Windows fixture supplies synthetic control files, prior state, logical lock ownership, service identity, observation and storage replies, clocks, database and repository commands. It substitutes OS path, ownership, privilege, confinement, executable and Linux monitoring checks. The host-specific prepare_config, service watcher, actual flock, provider, real elapsed limits, recovery after ambiguous writes and restoration remain outside WI045. A separately reviewed pre-import launcher, actual source and capacity verification, private approvals and a reviewed handoff remain necessary. Disregard this candidate if superseded. Retain prior archives, claims, failures and evidence for reconciliation. No rerun of an uncertain capture or production rollback is implied. This WI blocks no other WI.
