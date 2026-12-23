---
version: 1.0
last_updated: 2026-12-20
project: ATS
owner: cr
category: evidence-pack
status: stable
related_wi: WI-20261220-ATS-012
---

# Evidence Pack · WI-20261220-ATS-012

## Summary

Independent review reproduced two false successes in [WI010](WI-20261220-ATS-010-evidence-pack.md). Both were corrected and retested in the disposable MySQL rehearsal only. [REQ](../user/REQ-20261220-ATS-005.md) stage 8, Windows, local main `2076274` plus existing working changes, 2026-12-20 KST.

## Scope / DoD Check

- [x] Test one explicit simulated sales launch, failed update rollback, matching new activity and replay of an older copy.
- [x] Check protected profiles, exact table inventories and original rows through additive candidate DDL.
- [x] Exercise the WI013 and WI014 checks in MySQL. No application change belongs to WI012.

## Reference Documents (Tier 0–2)

[Handoff](WI-20261220-ATS-012-handoff.md) under `.claude/config/context-injection-rules.json`, cr independent review.

| Tier | Injected pointers | Purpose |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary,evidence-pack-standard}.md | Boundaries and evidence |
| 1 | docs/policies/{security-policy,quality-gates,access-control-policy}.md | Isolation and least privilege |
| 2 | docs/index.md, docs/templates/eval-report-template.md, WI-20261220-ATS-003 through 006, docs/design/api-spec.md, docs/ui, react-best-practices/AGENTS, frontend-standards | Context only for this backend rehearsal |
| 2 | WI-20261219-ATS-019 and 020, WI-20261220-ATS-010 and 011, REQ-20261220-ATS-005 | Table disposition, held work and counter policy |

## Evidence Pointers

- [Java fixture](../../src/test/java/com/atstudio/atstudio/service/B2TrialErasureMysqlFixture.java) lines 101–232 and 418–460. An admin in the roster, a pending playlist replacement, a renamed table during offline replay and a trial owner in a synthetic sales table are rejected. IDs 9–14 stay masked with all six orders held through replay. Cases include a DONE order missing its payment, READY with a provider attempt and a settlement linked by order string alone. The fixture then simulates independent resolution. No live outcome was inferred.
- Same file lines 282–417 and 477–493. Closed copies retain the admin, an unrelated user, a nontrial grant and license, shared thumbnail and audio. A unique InnoDB insert under `fixture_control.sale_start` precedes updates in the same transaction. It binds one launch to the closed ledger head across JVMs and both restored schemas. A forced exception after the track update rolls back the insert and changed counts. An authorized retry is modeled only after checking the empty marker and both original count sets.
- [Python harness](../../scripts/validation/synthetic-full-restore/rehearse_b2_erasure.py) lines 19–36, 61–94 and 97–204. Independent table names and types, separate disposable control schema, all user columns for IDs 1, 2 and 5 compared to the seed, counter checks at each step, original row fingerprints, simulated post-launch activity and rejected repeats. The launch record sits outside both snapshots on the same temporary server.

## Commands & Outputs / Tests

1. Local read-only Git identity and targeted source inspection. The original WI010 harness was run in memory with two extra steps before candidate DDL. Updating the first track back to one download and nine plays then invoking cutover again returned PASS and changed the four counts from `1 1 1 9` to `1 0 1 0`. Renaming `site_settings` to an unrelated name also yielded PASS for all 52. These were fixture defects.
2. Python in-memory inventory tests passed exact names, substitution, view, extra and missing cases at both 52 and 62 tables. Parsed source and candidate table name sets matched the fixed inventories.
3. `python -B scripts/validation/synthetic-full-restore/rehearse_b2_erasure.py` reached cutover and exited 1 at the new cross-schema check at 01:00:22 KST. A separate two-table fixture reproduced MySQL 1267 from different collations. Byte comparison of the two heads passed on that fixture. The failed run is excluded from the success below.
4. Same command, fresh disposable MySQL 8.0.45, Java 17.0.12, offline Gradle B2 test classes, 01:00:53–01:01:43 KST. Exit 0. Prepare, substitution, mixed, withdraw, restore, close, rollback, fault, cutover and two independent repeat attempts passed. Both repeat attempts required a duplicate key. All 52 original row fingerprints matched after adding the ten expected empty tables. Disposal confirmed with zero remaining rehearsal directories. Scoped `git diff --check` passed.

| Track and corresponding album | Before launch, including rollback after the fault | Committed launch | After new activity and rejected repeat |
|---|---|---|---|
| 1, one surviving like per object | 2 / 1 / 2 / 9 | 1 / 0 / 1 / 0 | 2 / 1 / 2 / 9 |
| 2, no surviving likes | 1 / 1 / 1 / 3 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |

Order is track likes, downloads, album likes, plays. The second restored copy retained the original values. Source SHA-256 prefixes at the successful run were `47C855620EFB324C` for the Java fixture, `F2F92EC2D6B78C77` for the harness and `1F86EFDA89B6FA35`, `4FDBEA92BC1F25CD`, `11A911510126F407`, `2F0105ADE42419AF` for B2TrialErasureService, WorkGate, Records and Files respectively.

## Risks / Rollback

The launch guard exists only in this fixture and disappears with its server. No real sale, deployed service, backup, scheduler, external provider, power-loss recovery or migration reversal was tested. Fingerprints assess rows across DDL, not schema equivalence. Revert only the WI012 additions in the two linked files and these two reports. Keep WI010 and other worktree changes intact. No operational data rollback applies.
