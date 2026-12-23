---
version: 1.0
last_updated: 2026-12-20
project: ATS
owner: cr
category: evidence-pack
status: stable
related_wi: WI-20261220-ATS-020
---

# Evidence Pack · WI-20261220-ATS-020

## Summary and scope

The independent stage 9 review reproduced 27 incorrect VERIFIED outcomes in the offline watcher. The corrected watcher passed 28 test methods and a normal synthetic week. The count of 27 refers to input variants across six test methods.

- [x] Reproduce invalid successes, tighten the local verifier and rerun focused and full watcher checks.
- [x] Verify that incomplete weeks remain on hold and final missing ticks appear in the closing report.
- [x] Keep the policy, dates, repository, run identity and restore boundary unchanged. No operational module edits.

The cr reviewer ran the checks on Windows with Python 3.14.3 on 2026-12-20 KST. Shared main was at `207627434fa350a8908f9d4eb02d1115a9ce9496` with existing working changes. Both WI017 scripts were already untracked.

## Reference documents

[Approval](../user/REQ-20261220-ATS-007.md) · [Handoff](WI-20261220-ATS-020-handoff.md) · [Summary](../user/WI-20261220-ATS-020-summary.md). The cr role uses tiers 0 and 1 under `.claude/config/context-injection-rules.json`.

| Tier | Injected paths | Purpose |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary,evidence-pack-standard}.md | Scope and reproducibility |
| 1 | docs/policies/{security-policy,quality-gates,access-control-policy}.md | Isolated review |
| 2 | docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md | Decision and report context. No UI change |
| 2 | [Sales readiness](../user/WI-20261219-ATS-020-summary.md), [WI017](WI-20261220-ATS-017-evidence-pack.md), [WI012](WI-20261220-ATS-012-evidence-pack.md), [WI015](WI-20261220-ATS-015-evidence-pack.md), windows_roundtrip.py | Historical evidence and rehearsal boundaries |

## Evidence pointers

[sales_watch.py](../../scripts/validation/synthetic-full-restore/sales_watch.py) lines 19–26 and 57–95 validate integer versions, explicit offsets, microsecond precision or coarser, window order and distinct nonzero artifact identifiers. [released_capture](../../scripts/deployment/backup/online_monitor_evidence.py) still validates the receipt, run, status, time order and exact identifiers. The tighter checks apply only to the synthetic drill.

Watch at lines 98–142 retains accepted snapshot and content manifest identities. [online_capture.py](../../scripts/deployment/backup/online_capture.py) lines 431–437 include capture identity and capture time in the content manifest. Unchanged SQL dumps and reference lists may recur on different nights. Closing the simulated week with `finish()` records any remaining missed ticks. During the week `summary()` keeps incomplete work on hold without prematurely flagging upcoming dates.

[test_sales_watch.py](../../scripts/validation/synthetic-full-restore/test_sales_watch.py) uses `replace_artifact` and `rebind` to update all four views and recompute the receipt. The final-night cases expect six verified nights, an alert for the seventh, hold true and restore_verified false.

| Invalid evidence | Previously VERIFIED | Corrected refusal |
|---|---:|---|
| Boolean true or floating 1.0 in the outer or nested version | 4 | INVALID_VERSION |
| Zero dump, reference or content manifest digest | 3 | PLACEHOLDER_ID |
| First night's content manifest on the last night's new point | 1 | CONTENT_MANIFEST_REPLAY |
| Observer time 23:40:00.0000009 KST | 1 | INVALID_TIME |
| Invalid separator or offset +08:60 at each of six timestamps | 12 | INVALID_TIME |
| One identifier copied across two of four distinct artifact roles in one run | 6 | ARTIFACT_ALIAS |

The all-zero snapshot was already refused as POINT_REPLAY. It now reports PLACEHOLDER_ID and is excluded from the 27. Release and inventory are independent observations after worker completion. Both must precede the observer. The tests retain valid UTC, KST, fractional seconds and unchanged dump cases.

## Commands and results

Run from the repository root on Windows. The project test workflow used the scoped Python unittest runner. The baseline CLI returned 0 and all original 16 methods passed.

```powershell
python -B scripts/validation/synthetic-full-restore/test_sales_watch.py SalesWatchTest.test_version_requires_integer SalesWatchTest.test_zero_placeholders SalesWatchTest.test_replayed_content_manifest_on_new_point SalesWatchTest.test_submicrosecond_overrun SalesWatchTest.test_malformed_clock_fields -v
python -B scripts/validation/synthetic-full-restore/test_sales_watch.py SalesWatchTest.test_inconsistent_artifact_roles -v
python -B scripts/validation/synthetic-full-restore/test_sales_watch.py SalesWatchTest.test_inconsistent_artifact_roles SalesWatchTest.test_unchanged_dump_and_reference_list_allowed -v
python -B scripts/validation/synthetic-full-restore/test_sales_watch.py -v
python -B scripts/validation/synthetic-full-restore/sales_watch.py
Get-FileHash scripts/validation/synthetic-full-restore/*sales_watch*.py
```

1. Before the first correction the five focused methods exited 1 with 22 failed assertions, including the single changed refusal reason. The same five then passed. The intermediate suite passed 27 methods.
2. Before the distinct-role correction the alias test exited 1 with six incorrect successes. After correction the two focused methods passed.
3. Final watcher suite passed 28 of 28 methods in 0.032 s with zero skips. The CLI exited 0 with seven VERIFIED dates from 2000-01-01 through 2000-01-07, hold false, empty alerts, synthetic true and restore_verified false.

MA and the cr reviewer separately exercised all 128 combinations of present and missing ticks. Only the complete week cleared the hold. All 127 incomplete weeks retained the hold, and the cr repeat also checked every missing date and count. Minimal reproduction from the repository root follows.

```powershell
@'
from itertools import product
import sys
sys.path.insert(0, "scripts/validation/synthetic-full-restore")
from sales_watch import Watch, SLOTS, TICKS, fixture, encoded
for present in product((False, True), repeat=7):
    watcher = Watch()
    for slot, tick, observed in zip(SLOTS, TICKS, present):
        if observed:
            assert watcher.tick(tick, encoded(fixture(slot))) == "VERIFIED"
    closed = watcher.finish()
    assert closed["alerts"] == {str(slot.date()): "MISSED_TICK" for slot, ok in zip(SLOTS, present) if not ok}
    assert closed["verified"] == sum(present)
    assert closed["hold"] == (not all(present))
    assert closed["restore_verified"] is False
'@ | python -B -
```

| File | WI017 input SHA-256 | Final SHA-256 |
|---|---|---|
| sales_watch.py | `88A41E47FDF057A55BA482B87E655620F9210021A9F4633803E670F98F3C2571` | `6BDF849134CD4C1E1E2D8A2AB03A6B37E65C3595EFBC0686390741C23F35D633` |
| test_sales_watch.py | `7FAA93CC77F42148621BF9585370568AAB34BB059BE106F36B5B0B93CDCE05F2` | `71902E31BEA03F28FC9EE76E10CBFA237E11A22CB90154AEC383D07200320C22` |

## Risks and rollback

All data and clock ticks lived in memory and disappeared on process exit. No database, backup store, schedule, external service or alert channel was accessed. A single process simulates trusted views and cannot establish independent authenticity, on-disk integrity, durable replay protection or watcher availability. The explicit close step can surface final gaps only when invoked. No actual restore or real-time week was tested.

To withdraw this review, reverse only the WI020 edits in the two Python files using the WI017 inputs identified above. Preserve the original untracked files and historical evidence. No operational rollback is needed. The handoff lists no dependent WI.
