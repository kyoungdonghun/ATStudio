# Evidence Pack: WI-20261220-ATS-010

## Summary

REQ-20261220-ATS-004 ⑧. Local qa-integ on 2026-12-20 KST, dirty main 2076274. The separate one-time synthetic reset resolved reproduced counter drift. Real sales cutover remains on hold.

## Scope / DoD Check

- [x] Execute B2TrialErasureService against disposable loopback MySQL with generated users, rights, orders, files and a separate ledger.
- [x] Reject stale plans and heads, repeat close and replay, retain pending orders until simulated independent resolution and prevent old-copy startup.
- [x] Compare protected data, remaining rows and additive candidate DDL in the isolated fixture. No production edits.

## Reference Documents (Tier 0-2)

Injected via WI-20261220-ATS-010-handoff.md under .claude/config/context-injection-rules.json for qa-integ.

| Tier | Pointers | Use |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary,evidence-pack-standard}.md | Scope and evidence |
| 1 | docs/policies/{security-policy,quality-gates,access-control-policy}.md | Local isolation |
| 2 | docs/index.md, docs/templates/eval-report-template.md, WI-20261219-ATS-019 and 020 evidence, REQ-20261220-ATS-004 | Recovery and disposition. Other UI and related WI pointers remain in the handoff. |

## Evidence Pointers

- src/test/java/com/atstudio/atstudio/service/B2TrialErasureMysqlFixture.java (prepare, close, restoreAfterClose, verifyClosed, preserved) seeds matching aggregate values and checks both closed copies. One pending order survives replay with status intact. The simulated resolution changes only synthetic rows. Repeated closes fail, repeat replay erases zero, and the independent head stays fixed. No additional mock provider calls.
- scripts/validation/synthetic-full-restore/rehearse_b2_erasure.py (exercise, check_candidate) restores the same dump and files into a third schema and separate directory after closure. Both copies retain admin, unrelated user, paid license and subscription, catalog links, shared thumbnail and audio bytes. Trial owners, payment orders, agreements, subscription payments, pending files, verification tokens and selected private files are absent at completion.
- src/main/java/com/atstudio/atstudio/service/B2TrialRecords.java lines 99–101 delete album likes, track likes and download rows. In two initial runs all three detail counts reach zero. Both databases retain tracks.like_count, tracks.download_count and albums.like_count at 1 each. The first run and its strengthened rights and serialization rerun both reported HOLD despite exit 0.
- Under the subsequent user policy, add a paid user's retained like per table and nine plays (schema.sql 241–243 and 992). Before transition both copies have 2/1/2/9 for track likes, downloads, album likes and plays. The fixture-only cutover method resets downloads and plays once and recomputes both likes from remaining rows within one transaction. Protected files and rights are checked before and after. No application or scheduled reset.
- After synthetic cutover only on the second schema, apply src/salesCandidate/resources/{sales-order-evidence,sales-license-evidence,sales-refund}.sql in order. Compare sorted SHA-256 row fingerprints for all 52 original tables and check each of 10 expected new tables for zero rows. This checks row values only, after reset, excluding schema equivalence.

## Commands & Outputs / Tests

- Local qa-integ ran `python -B scripts/validation/synthetic-full-restore/rehearse_b2_erasure.py` on Windows with MySQL 8.0 and Java 17. Initial run passed prepare, withdraw, restore, close, rollback, 52 unchanged and 10 empty, disposal, exit 0 with HOLD 1 1 1 twice.
- Final same command at 00:51 KST passed prepare, withdraw, restore, close, rollback, cutover, 1/0/1/0 on transition copy, untouched 2/1/2/9 on rollback copy, 52 unchanged fingerprints, 10 empty tables and fixture disposal. Exit 0.
- MA reported 00:48 KST supporting checks `./gradlew.bat --offline --no-configuration-cache -Pb2Test=true test --tests '*B2Trial*Test' --tests '*B2TestReleaseTest'` 47/47 and `python -B -m unittest discover -s scripts/validation/synthetic-full-restore -p 'test_b2_*roundtrip.py'` 10/10.
- Scoped git diff --check passed.

## Risks / Rollback

No existing database, real backup, schedule, remote access, provider, billing, delivery or paid startup tested. The reset is fixture-only. An operational tool would need a separate one-time guard and an independent inventory. No proof of production completeness, interruption at every boundary, migration rollback or preservation of later real transactions. Discard only these fixture changes and companion reports to undo the test extension. Never reuse the synthetic rollback as an operational restoration procedure.
