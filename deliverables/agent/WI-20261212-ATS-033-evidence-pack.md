# Evidence Pack · WI-20261212-ATS-033

2026-12-12 KST · re · local Windows Python 3.14.3 · main 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 with existing shared changes. [Handoff](WI-20261212-ATS-033-handoff.md) · [REQ007](../user/REQ-20261212-ATS-007.md) · [Korean summary](../user/WI-20261212-ATS-033-summary.md).

## Summary and scope

The WI031 renderer, dispatch windows, adapted PC calendar and eight proxy aliases agreed on seven synthetic dates. The original PC probe rejected the new protocol without an adapter.

- [x] Use only the verified WI031 archive for the worker code. Use an explicit synthetic first date. Reject stale inputs, mismatched schedules, missing evidence, schema or limit drift and malformed previews.
- [x] Exercise the original poller with synthetic packets, an in-memory SQLite journal and no external transport. Check cleanup and interpreter isolation.
- [x] Preserve the historical worker, PC scripts, schedules, evidence and Git index. No real credentials, private target configuration, provider, installation, billing or deployment.

## Reference documents

Handoff inputs under .claude/config/context-injection-rules.json for re, local reliability verification.

| Tier | Context |
| --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md for scope, Python conventions, evidence and terminology |
| 1 | docs/policies/{security-policy,quality-gates}.md for privacy and tests |
| 2 | docs/index.md, REQ-20261212-ATS-007 and WI-20261212-ATS-001/020/021/024/028/029/030/031 for the completed pilot and B2 changes. scripts/deployment/backup/{b2_native,successor,full_restore_prep}, scripts/deployment/b2_nginx.py and build/WI-20261212-ATS-031/b2-daily.zip for implementation and rehearsal boundaries |

## Evidence pointers

| Source or output | SHA-256 |
| --- | --- |
| [calendar_check.py](../../scripts/deployment/backup/b2_rehearsal/calendar_check.py) | `bda5ef0666a61f20861a5dce72ab9167c06bf45ee575c4018d8f0c50f0aa57ee` |
| [test_calendar_check.py](../../scripts/deployment/backup/b2_rehearsal/test_calendar_check.py) | `d710c4b4253e019737b879363ba576dec39a6f61a3d61a27af4861427f93b77d` |
| [WI031 ZIP](../../build/WI-20261212-ATS-031/b2-daily.zip), 377,926 bytes before and after | `4e85baae1a2bb4514bae14b449ce04f913b3986e8440e51611f5469004be472b` |
| WI031 custody.json | `280c5c0e14b523f6ad3a140b0d5467339ff3a6374479a22b2c1bea25a4e33eb1` |
| [WI021 planner](../../scripts/deployment/backup/successor/plan.py) | `27506b811ecac637f759ec6faf2bc816b18524151cbd863bc7cf8783114483b5` |
| [Historical PC](../../scripts/deployment/backup/daily_windows.py) | `8aa6ac67cc03b1cb2912fc15c602b8ef99e944fc2dac1879c8667d9878784181` |
| [Schema](../../src/main/resources/schema.sql) | `582e467cb43f5bdc356eb7d4709facf6d5e81f2f6b1051a3aef97dcd71705eca` |
| [Synthetic year-crossing preview](../../build/WI-20261212-ATS-033/preview.json), PowerShell ASCII | `038014ea700b15e2f7f65b3394dea3e4f26f3ab93f525b9fc0ae35eaad6a2c3c` |
| [Reviewed tests](../../build/WI-20261212-ATS-033/review.log) | `0698067332ac27c86b60dcb118a19969740f8490a7513db46d518af75dbb98a7` |

[Archive check](../../scripts/deployment/backup/b2_rehearsal/calendar_check.py#L42) bounds the read, checks the outer digest before parsing, then validates custody and all 21 members. An isolated interpreter imports the verified temporary copy. [Calendar](../../scripts/deployment/backup/b2_rehearsal/calendar_check.py#L77) checks the packaged B2 cost model, schema digest and 52 names, mode and reference JAR pin, enforces the packaged limits and calls b2_units.render with synthetic PIDs, a documentation address and a synthetic bridge. These hashes cannot pin a real target. The current JAR, database and service configuration were not measured here.

The initial developer probe stopped at B2_LIMITS. WI021 used 64 MiB for SQL while WI031 b2_checks.MAXIMUMS uses 16 MiB from online_restore.MAX_SQL. The adapter verifies this exact discrepancy, requires the other limits to match and uses WI031 limits in the disposable interpreter. A subsequent probe stopped at DAILY_MODEL_REQUIRED because the independent policy comparison lacked cost_model. Supplying the packaged B2 model fixed that probe. The WI021 timer method is overridden in the local subclass. No historical source file changed.

The date range uses the WI031 minimum of 2026-12-13 and fits seven calendar days. No default date or clock-based operational approval exists. The planning model checks the 02:51 to before 03:00 KST witness interval, start from 03:00 to before 03:01, release before 03:29, publication by 03:30 and PC eligibility from 03:35. The eight exact locations cover the policy-specific probe and seven packets. The proxy uses a placeholder ACL. A complete native proxy configuration was never loaded or applied.

## Commands and results

From repository root. Use a fresh local output directory for any retained preview. The recorded run used build/WI-20261212-ATS-033 with process TMP, TEMP and TMPDIR directed to its disposable tmp child.

```powershell
$tool = 'scripts/deployment/backup/b2_rehearsal/calendar_check.py'
python -I -B -m unittest discover -s scripts/deployment/backup/b2_rehearsal -p test_calendar_check.py -v
python -I -B $tool --first 2026-12-29
python -I -B $tool --first 2026-12-29 --check build/WI-20261212-ATS-033/preview.json
python -I -B $tool --first 2026-12-30 --check build/WI-20261212-ATS-033/preview.json
```

The original preview was piped to Set-Content -Encoding ascii at the fresh path. The same date produced SYNTHETIC_CALENDAR_MATCH with exit 0. A shifted date produced CALENDAR_HOLD with exit 2. The second command only prints to stdout. No files are installed by these checks.

## Tests

The project test reporting convention was applied to focused Python unittest discovery. [First run](../../build/WI-20261212-ATS-033/first.log) passed 7 of 7 in 5.565 seconds. The initial positive poll used an already translated probe. MA requested a stronger adapter test. [Final run](../../build/WI-20261212-ATS-033/review.log) passed **8 of 8** in 5.472 seconds with no failures or skips. Counts overlap. The child PC assertions are part of one of the eight tests.

- Examples begin 2026-12-13, 2026-12-29 and 2028-02-26. The tests cover the year boundary, leap day, strict dates, stale previews, duplicate keys, oversized or missing evidence, archive and custody corruption, legacy timer, weak ACL, stale alias, changed schema, 64 MiB SQL substitution and caller import isolation.
- [PC exercise](../../scripts/deployment/backup/b2_rehearsal/test_calendar_check.py#L164) changed the dates, policy and prefix only in the disposable interpreter. The unchanged probe logic returned TRANSPORT_UNKNOWN for a raw ATSMON2 probe. A test-only adapter checks the exact current ATSMON2 policy plus LF before translating to the original poller's expected ATSMON1 marker. A previous policy and an ATSMON1 input both failed. Synthetic fixture states went through the packaged b2_receipt._payload and in-memory test HMAC, then the actual daily_windows.poll and verifier. All seven dates remained quiet at 03:34:59, recorded VERIFIED at 03:35 and met the stop condition only after day seven. SQLite held seven records and closed. The child denied socket and subprocess operations. The temporary root had zero remaining entries.

## Risks, rollback and follow-up

No PC enrollment, runnable timer, sender, signed witness, archive installation or operational authority was created. The historical [monitor](../../scripts/deployment/backup/daily_windows.py#L42) and [registration script](../../scripts/deployment/backup/Register-DailyPilotMonitor.ps1#L4) retain the previous policy. The monitor also enforces an old sender billing month. A separately reviewed adapter, new private enrollment, sender authorization and native Windows, TLS, nginx, Linux and storage checks remain necessary. This exercise did not prove an actual backup, its restore, an alert or a provider cost bound.

Withhold the new preview and its two tools on drift. Preserve the WI031 archive, historical configuration and all earlier records. No service rollback is needed. WI034 follows WI032 and WI033 for combined review.
