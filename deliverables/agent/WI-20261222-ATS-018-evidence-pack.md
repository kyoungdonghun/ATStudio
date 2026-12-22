# Evidence Pack · WI-20261222-ATS-018

## Summary

On 2026-12-22 KST, cr reproduced quota and rollover defects, corrected the local adapters and built two separately pinned review archives. [User summary](../user/WI-20261222-ATS-018-summary.md).

## Scope / DoD Check

- [x] Reproduce boundary failures and distinguish definite pre-submit refusal from worker uncertainty.
- [x] Exercise restart, concurrency, trial capacity, monitor continuity, KST boundaries and both extracted archives.
- [x] Preserve WI015 bytes and exclude external, operational and Git writes.

## Reference Documents (Tier 0-2)

[Handoff](WI-20261222-ATS-018-handoff.md) under .claude/config/context-injection-rules.json for cr, review, required tiers 0 and 1.

| Tier | Input pointers | Purpose |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope, engineering, traceability |
| 1 | docs/policies/{security-policy,quality-gates}.md | Synthetic fixtures and verification |
| 2 | docs/index.md, [REQ](../user/REQ-20261222-ATS-007.md), [design](../user/WI-20261222-ATS-003-summary.md), [WI014](WI-20261222-ATS-014-evidence-pack.md), [WI015](WI-20261222-ATS-015-evidence-pack.md), [WI016](WI-20261222-ATS-016-evidence-pack.md) | Prior boundaries and immutable artifacts |
| Task | scripts/nhn_mail/{package.md,trial.py,PC.md,VPS.md} | Adapter contracts and reservations |

## Evidence Pointers

- [package_runner.py](../../scripts/nhn_mail/package_runner.py) Plan, Reservations and Metered enforce positive calendar years, host shares, atomic two-unit trial claims, matching history totals, file identity and a final KST worker window. A full or stale-month allocation records a definitive refusal before the worker. Damaged state and uncertain worker results stay held. The relay requires a distinct authorized replacement after reviewing a refusal.
- The VPS fixture runs the WI017 producer through in-memory SMTP twice for the same window. The PC fixture uses the WI019 optional reservation callback only for requested alerts. The independent sale runner uses the TRIAL interface outside these two archives. [Operating limits](../../scripts/nhn_mail/package.md).
- [package_kits.py](../../scripts/nhn_mail/package_kits.py) pins the shared runner, both WI017 adapters and their producer inputs, the WI019 PC adapter and the prior distribution. [Kit checks](../../scripts/nhn_mail/test_package_kits.py) and [quota checks](../../scripts/nhn_mail/test_package_reservations.py) use disposable state.

## Commands & Outputs / Tests

Windows, Python 3.14.3, main 207627434fa350a8908f9d4eb02d1115a9ce9496 plus local working files. Run from the repository root.

1. `python -B -m unittest discover -s scripts/nhn_mail -p 'test_package_reservations.py' -v` against the pre-fix runner (SHA-256 8884fe49b3368a20d8c282fc42f8ab90a7bb667e7159110ba2e958a7dea3cf04) failed 5 of the first 6 checks. It allowed a worker call over month end, partial history loss, file replacement and year zero. An exhausted quota became unknown. Worker reply loss already held correctly. The same six then passed. The expanded subset passed 11 of 11.
2. `python -B -m unittest discover -s scripts/nhn_mail -p 'test_package*.py' -v` passed 24 of 24 in 20.301 seconds. Four races each used eight requests for one unit and replayed after restart. Shared or distinct events and accepted or lost responses each produced one call and one reservation. The PC verified receipt consumed zero units. Deadline and midnight holds preserved previously committed claims. Both extracted archives exercised OfflineBridge.
3. `python -ISB scripts/nhn_mail/package_kits.py` twice produced identical bytes under build/WI-20261222-ATS-018. `Get-FileHash build/WI-20261222-ATS-018/*.zip,build/WI-20261222-ATS-015/*.zip` confirmed both new hashes and both unchanged WI015 hashes.

| Kit | SHA-256 |
|---|---|
| PC.zip | e91ab5b9ca1c0a613d7b11f7bcf02e1fbbe2988bd79b0d863bb78d4f8cab3e8b |
| VPS.zip | 95099e4c1822be267ee86f5713a5b9a534f535b94101bdb5f0cec789eb96325d |

## Risks / Rollback

The fixtures assume independently reconciled shares and a single authoritative journal per assignment. The aggregate example covers eight fictional units including one unrelated unit. A full stale copy at startup, outside spending and provider processing across dates cannot be ruled out locally. No production claim, account, credential, scheduler, payment, delivery, restore or live transport was exercised. Withdraw the offline candidates, retain both generations and all claims, and reconcile independently before any new authorization. No dependent WI.
