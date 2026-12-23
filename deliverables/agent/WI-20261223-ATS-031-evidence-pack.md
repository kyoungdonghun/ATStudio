# Evidence Pack for WI-20261223-ATS-031

## Summary and scope

Independent CR review of [WI027](WI-20261223-ATS-027-evidence-pack.md) on Windows, Python 3.14.3, 2026-12-23 KST. Local working tree on main at 7fec0b9010a6520ed86d68837b3e370bb53c867a with unrelated changes. Both initial Python file hashes matched WI027.

- [x] Reproduce the rehearsal and review timing, lost evidence, retained receipts and replay refusal.
- [x] Correct incomplete receipt reporting, malformed week handling and missing candidate media checks. Retest with synthetic data.
- [x] Separate simulated decisions from operating requirements and the dated reservation.

## Reference documents

[Handoff](WI-20261223-ATS-031-handoff.md) under `.claude/config/context-injection-rules.json`, role cr, independent review, required tiers 0 and 1.

| Tier | MA context | Use |
| --- | --- | --- |
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` | Scope, evidence and terminology |
| 1 | `docs/policies/{security-policy,quality-gates}.md`, `docs/architecture/system-design.md` | Isolation and review |
| 2 | [Entry](../../docs/index.md#current-decision-entry), [REQ003](../user/REQ-20261223-ATS-003.md), [REQ031](../user/REQ-20261220-ATS-031.md), [WI121](../user/WI-20261220-ATS-121-summary.md), WI027 above and [WI018](../user/WI-20261223-ATS-018-summary.md) | Approval, roadmap and historical limitations |

React inputs do not apply. Compared the runbook against [WI016](WI-20261223-ATS-016-evidence-pack.md) and [WI023](WI-20261223-ATS-023-evidence-pack.md). The latter records the MA's one future slot at 23:00 as observed at 16:50–16:56 KST. No current scheduler or storage query was made.

## Evidence pointers

- [Review](../../scripts/validation/sales_readiness.py#L115) and [receipt test](../../scripts/validation/test_sales_readiness.py#L64). A simulated loss after all replies now yields 7 claims, 6 retained receipts and UNKNOWN. The previous COMPLETE described the local file alone. The original overall hold remained effective throughout. A second dispatch was refused and readback still matched. Sender deletion after a claim, lost reply or full delivery still retained 0, 1 or 7 receipts and all claims.
- [Timing cases](../../scripts/validation/test_sales_readiness.py#L96) cover a missed final tick, absent report, late capture or inventory, premature release, early or late observation, failed worker, mismatched snapshot and changed observer receipt. A later clean week cannot displace any of these histories. Both decisions stay blocked.
- [Decision checks](../../scripts/validation/sales_readiness.py#L137) and [invalid week tests](../../scripts/validation/test_sales_readiness.py#L143). Check the pinned week before decoding and report WEEK_UNRESOLVED for absent or malformed week values.
- [Media tests](../../scripts/validation/test_sales_readiness.py#L191) cover matching bytes, missing, changed or additional files, mutable substitutes and identical stream drift on both views. Require a separate empty destination inventory before closure and compare both inventories to retained snapshot bytes before return.
- [Runbook](../../deploy/single-vps/runbooks/sales-readiness.md) distinguishes the fixture from real monitoring and [summary](../user/WI-20261223-ATS-031-summary.md) records the remaining decisions.

## Commands and tests

~~~powershell
python -I -S -B scripts/validation/test_sales_readiness.py -v
python -I -S -B scripts/validation/sales_readiness.py
python -B -m unittest discover -s scripts/validation/synthetic-full-restore -p "test_sales_watch*.py"
Get-FileHash scripts/validation/*sales_readiness.py,deploy/single-vps/runbooks/sales-readiness.md
~~~

Original 14 passed in 1.086 s. First focused run of 3 tests produced 11 assertion failures. One involved the missing receipt, four accepted mutable equivalents and six expected a candidate-specific reason for a previously unsupported field. All three passed after correction. A separate unreadable-week test initially produced six TypeErrors across both decisions. A targeted rerun with timing and shared-drift cases passed all three.

Final readiness suite passed 18 tests in 1.337 s. Existing watch suite passed 48 in 0.591 s. These reruns overlap WI027. The CLI reported 7 simulated slots with no alerts, restore_verified false, two SYNTHETIC_COMPARISON_ONLY results and PRODUCTION_HOLD.

| File | SHA-256 |
| --- | --- |
| sales_readiness.py | 9f32cb4651c8fa4d0974b494187e5bd4b6bcd7f9bdbbd9bb878ffb21a816cc01 |
| test_sales_readiness.py | 87f54f615f64c0210941fed652628f75c1993166caefba254f3f589055b5d471 |
| sales-readiness.md | 017863542776ee3aa98e809ae301be980863ddd1c9ac1884bf4edab38cc3d698 |

## Risks and rollback

One host, trusted SQLite reservation store and generated in-memory media. No independent failure domain, authority rollback detection, real elapsed window, transport, human response, restored service, migration or commercial approval. No schedule, B2, provider, operational data or Git writes. To withdraw this change, revert only the WI031 edits to the three local files against WI027, preserving the reports and earlier evidence. No runtime rollback applies. Submit to integrated evidence under REQ003.
