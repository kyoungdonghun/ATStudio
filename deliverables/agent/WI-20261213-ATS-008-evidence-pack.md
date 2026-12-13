# Evidence Pack — WI-20261213-ATS-008

2026-12-13 KST · sa · Windows local · main 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 with existing shared changes.

## Summary and scope

- [x] Verified the WI007 sealed file set and generated a standalone file-only service and slice in memory.
- [x] Exercised simulated admission, monitoring, interruption and ordered recovery. Linux owner integration remains on hold.
- [ ] No live staging, host control, SSH, transfer, installation, DB import, remote observation, B1 continuity or actual cleanup proof in this WI.

## References

[Handoff](WI-20261213-ATS-008-handoff.md) pointers under .claude/config/context-injection-rules.json for sa, stage 4 host containment.

| Tier | Injected references |
|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md |
| 1 | docs/policies/{security-policy,quality-gates,access-control-policy}.md |
| 2 | docs/index.md, evidence-pack-standard, eval-report-template, [REQ002](../user/REQ-20261213-ATS-002.md), Dec 12 WI001, 020, 021, 024, 028–049 and WI036,041–043 builds, Dec 13 WI001–003. See handoff for complete backup script pointers. |
| 2 | [WI047](WI-20261212-ATS-047-evidence-pack.md), [WI006](WI-20261213-ATS-006-evidence-pack.md), [WI007](WI-20261213-ATS-007-handoff.md), full_restore_prep/{plan,native_ops,native_stage,native_driver,native_manage}.py |

## Evidence pointers

[Source](../../scripts/deployment/backup/b2_field_host/) · [Logs](../../build/WI-20261213-ATS-008/) · [Korean summary and prerequisite list](../user/WI-20261213-ATS-008-summary.md) · WI008 paragraph appended to REQ002.

| File | SHA-256 |
|---|---|
| envelope.py | 19c63e1f8f2f5787569feec0693abd2168fed7d277fe4a6c9b1b9a0f25132e0b |
| control.py | 3a6b65c1552df6be351908c9a86182f4499ee4c74461ac7b8c23304c01a53854 |
| workspace.py | 8974ddbb7ae93bb7d06d1a1e7f17a071ddee468fe52c9b22f0b548024a1be075 |
| wait_work.py | 5c0173792df1d2eeb36566db09589afbee3b053f9bad3424eb1459dd2c3b79df |
| test_host.py | a525a3ccd5aa78383b623807fb0f70671aa2446bb00d40eba34befaf827cbf5c |
| WI007 synthetic.zip | 4d0ed79adc25f7bc9397d36ea81021d5a857630265a85865de8335f9eb86a92d |
| final.log | 0e3026a33f53c10404a55f3c42879c1a84e43ed82739b41ce3b4beb1f6b8c1ee |

## Commands and tests

From the repository root with the original reviewed bytes. All additional pins are in envelope.PINS. The scoped Python unittest suite exercises deployment code only.

```powershell
$p = 'scripts/deployment/backup/b2_field_host'
python -I -B -S "$p/envelope.py" --offline
python -I -B -S "$p/test_host.py" -v
```

offline.log recorded OFFLINE_ONLY 4 2 FIELD_EXECUTION_HOLD. initial.log passed 14/14. Added host admission and bad result cases. final.log passed 16/16 in 0.253 seconds with zero failures or skips. Negative cases included missing and corrupt inputs, unavailable archive, changed B1, resource limits, conflicting mounts, no sample, interruption, lock loss and ambiguous stop. No prior test failure. Simulated recovery covers all seven acquisition prefixes. Only the fixed local files were actually read. No Linux system calls for service control or staging were tested.

## Risks, independent review and rollback

The CLI never installs or submits anything. The pinned plan supplies static isolation directives only. The former native_ops.pilot requires a nonempty next elapse while WI047/03 requires an empty value. The old fixed namespace, 43-table seed and production JAR cannot be reused. No existing owner implementation matching reserve_and_stage, same_lock, stop_and_verify_empty or pre_start_identity was found in scripts/deployment/backup outside the test double.

Before field execution require an independently reviewed single-use owner and bounded supervisor. Verify exclusive locks, durable claims and per-step device, inode and unit digest receipts before mutation. Enforce admission with the full staged WI047/03 probe, trusted tool paths, manager custody, no drop-ins, clean 2 GiB preallocated ext4 loop volume, dynamic UID handoff, effective namespace and mount identity, no outbound access, group floors, watchdog and post-cleanup pilot recheck. Require a bounded observation cadence independent of blocking manager calls. Validate the actual systemd directives, noexec binds, isolated Python and restic runtime on Linux. No release on uncertain ownership. The existing callable recovery sequence depends on an owner that checks empty cgroups before releasing units, loop binding before detach, no remaining mounts before image release and exact inventory before directory release. No general deletion is implemented. Withhold the candidate and preserve all records on drift. No host rollback needed. Handoff blocks no downstream WI.
