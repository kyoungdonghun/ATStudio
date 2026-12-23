# Evidence Pack · WI-20261212-ATS-034

2026-12-12 KST · qa-integ · Windows Python 3.14.3 · main at 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 with existing shared changes. [Handoff](WI-20261212-ATS-034-handoff.md) · [Approved scope](../user/REQ-20261212-ATS-007.md) · [Korean summary](../user/WI-20261212-ATS-034-summary.md)

## Summary and scope

- [x] Rechecked the WI020 candidate, rebuilt WI031 in a disposable directory and compared it byte for byte. Kept the original archive and release intact.
- [x] Reproduced a deterministic three-member inspection bundle and separate disabled local calendar. Verified positive, refusal and cleanup cases. Reviewed the [WI032](WI-20261212-ATS-032-evidence-pack.md) and [WI033](WI-20261212-ATS-033-evidence-pack.md) reports and confirmed their source and test digests.
- [x] Documented [operator checks](../../scripts/deployment/backup/b2_rehearsal/README.md). No installer, enrollment, activation, live input, real key, provider, external transport, bill, runtime change or Git mutation. The separate WI035 systemd exercise is outside this Windows test count.

## Reference documents

Injected context from the handoff under .claude/config/context-injection-rules.json for qa-integ, local Python integration.

| Tier | Pointers and purpose |
| --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md for scope, code, evidence and terms |
| 1 | docs/policies/{security-policy,quality-gates}.md for custody and verification |
| 2 | docs/index.md, REQ-20261212-ATS-007, WI-20261212-ATS-001/020/021/024/028–033, scripts/deployment/backup/{b2_native,successor,full_restore_prep,b2_rehearsal}, scripts/deployment/b2_nginx.py, scripts/validation/verify_b2_wi020.py and the WI031 ZIP for historical state, release identity, schedule and rehearsal limits |

## Evidence pointers

| Item | SHA-256 |
| --- | --- |
| [prepare.py](../../scripts/deployment/backup/b2_rehearsal/prepare.py) | `8e7376c8dae25701e428450a261d21d78c42dda4cc5b5ea815a4e5ce0ce904d5` |
| [test_prepare.py](../../scripts/deployment/backup/b2_rehearsal/test_prepare.py) | `278e50c2586e6663a6050420c5c85f9e9daf245cef57aed9e0bf07c7c21ecbe9` |
| [WI020 inventory](../../build/WI-20261212-ATS-020/SHA256SUMS) | `91476bd94b8a05fd8c316bb750471700864e3741b8bff4f665e8ba8d499930d6` |
| [WI031 worker](../../build/WI-20261212-ATS-031/b2-daily.zip), 377,926 bytes | `4e85baae1a2bb4514bae14b449ce04f913b3986e8440e51611f5469004be472b` |
| [WI034 inspection ZIP](../../build/WI-20261212-ATS-034/b2-inspection.zip), 387,810 bytes | `adba0f8b2b88a9daea6d8c6236ae94c6d2ad2ab99003058653de03165816053a` |
| [Local example](../../build/WI-20261212-ATS-034/calendar-example.json), 11,053 bytes | `4290c2bfce88b8ae6ef7b7808394be5cbd537c507c40950ce6b9e1acc2229d21` |

The release inventory covers 153 files totaling 71,866,195 bytes. The existing WI020 verifier checked 751 classes and 151 proxy asset matches. The WI031 packager ran without installation. The WI033 calendar child checked the packaged custody and schema, rendered the WI031 timer and used the 16 MiB dump limit. The WI034 example starts on December 13, distinct from the shifted December 29 WI033 test. Both calendars are synthetic.

The outer ZIP stores exactly SHA256SUMS, b2-daily.zip and host_check.py with fixed timestamps and regular 0644 modes. The calendar, signer, private inputs, app, test code and credentials are excluded. The digest comparison assumes trusted local review code. The embedded checksums provide integrity checks and do not authenticate their own origin.

## Commands and tests

From repository root. The first build reserves its directory exclusively. For an existing output, use only the verification commands.

```powershell
$lab = 'scripts/deployment/backup/b2_rehearsal'
$out = 'build/WI-20261212-ATS-034'
python -I -S -B scripts/validation/verify_b2_wi020.py
python -I -B -m unittest discover -s $lab -p 'test_*.py' -v
python -I -S -B "$lab/prepare.py"
python -I -S -B "$lab/prepare.py" --check
python -I -S -B "$lab/calendar_check.py" --first 2026-12-13 --check "$out/calendar-example.json"
Get-ChildItem -LiteralPath $out -File | Get-FileHash -Algorithm SHA256
```

Windows terminal results, no separate run log. The first eight focused WI034 cases passed. After adding a ninth case, initial combined discovery with an extra -S option passed 29 of 30. WI032 intentionally rejects no-site invocations before the simulated observation, yielding INVOCATION instead of OBSERVATION_FAILED. The host checker and its tests were unchanged. Using its documented -I -B test invocation, three focused CLI checks passed. Discovery then passed 30 of 30 in 8.884 seconds before the additional Linux check.

[WI035](WI-20261212-ATS-035-evidence-pack.md) exposed a false LAB_UNUSED blocker. The original in-memory candidate (387,612 bytes, SHA-256 `87d24944f361502685836a5b2fe0de277568adcfdc5b8f545a397bdcb712e4bf`) never became the disk output. The WI032 owner revised the unit-file query to include the known static basic.target. The earlier WI034 pins rejected the changed host input. After reviewing the updated check, the new expected host and outer ZIP digests were bound in prepare.py and test_prepare.py. A focused deterministic rebuild passed. Final combined discovery passed **32 of 32** in 9.623 seconds, zero failures and skips. The 15 host, eight calendar and nine preparation tests supersede the overlapping earlier counts. A disposable TMP, TEMP and TMPDIR root contained zero entries after the suite and was removed.

The fresh first build and independent --check both returned LOCAL_SYNTHETIC_ONLY with the new ZIP digest. The separate calendar invocation returned SYNTHETIC_CALENDAR_MATCH. Get-FileHash matched both outputs. No output directory was overwritten.

The WI034 cases checked a second independent rebuild, exact digest inventory, isolated CLI refusal, disabled example, missing and altered inputs, WI020 contamination, rebuilt worker drift, existing outputs, extra files, altered or missing outputs and error redaction. Disposable destinations and the failed rebuild directory were removed and their absence asserted.

### Sizing illustration

An isolated Python -I -S -B import of the pinned WI031 ZIP reproduced the MA's arithmetic. With b2_checks.MAXIMUMS and pilot_min_start_seconds=1650, b2_observe.estimate_seconds(config, 575, 10346310503) returned 1,481 seconds. This combines [December 6 historical files · public summary](../../docs/registry/git-checkpoint-20261223.md#december-6-and-7-recovery-inputs) (422 files, 10,274,444,308 bytes) with the WI020 candidate (153 files, 71,866,195 bytes). The synthetic pair (800, 11000000000) raised DAILY_ENVELOPE. Neither calculation measures the current VPS, actual duration, operational admission or provider charges.

## Risks, rollback and follow-up

WI001 recorded an expired timer, a disabled PC task and 14 historical snapshots. Freshly reconcile this exact baseline and retain any extra snapshots. WI033 proved that the old monitor rejects ATSMON2. Require a new PC integration and separate Linux erasure-ledger signer, monitoring and alert approvals before real backups. Revalidate live inputs, limits, exclusion data, isolation, actual timing, cost, end-to-end receipts and restore separately. Withhold the candidate on any discrepancy. Preserve claims, history, snapshots and failed outputs. No service rollback is needed. WI034 itself blocks no follow-up.
