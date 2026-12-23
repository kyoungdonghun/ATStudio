---
version: 1.0
last_updated: 2026-12-20
project: ATS
owner: cr
category: evidence-pack
status: stable
related_wi: WI-20261220-ATS-013
---

# Evidence Pack for WI-20261220-ATS-013

## Summary

B2 erasure now rejects mixed sales schemas, invalid registry owners and changed account bindings. Conflicting payment evidence holds both key cleanup and deletion of the payment graph. [Approved scope](../user/REQ-20261220-ATS-005.md) covers local synthetic tests only.

## Scope and DoD

- [x] Check the roster and archive inventory before mutating the ledger or replaying exclusions.
- [x] Reproduce a stale owner binding and an unsupported provider cleanup decision.
- [x] Test accepted and held cases in isolated Java tests and coordinate integrated MySQL checks with WI012. No provider or operational action.

## Reference documents

[Handoff](WI-20261220-ATS-013-handoff.md) and `.claude/config/context-injection-rules.json` for cr review, required tiers 0 and 1.

| Tier | Injected references | Purpose |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary,evidence-pack-standard}.md | Scope and evidence |
| 1 | docs/policies/{security-policy,quality-gates,access-control-policy}.md | Access and recovery |
| 2 | docs/index.md, docs/templates/eval-report-template.md, docs/design/api-spec.md, WI-20261220-ATS-003 through 006, docs/ui/, .agents/skills/react-best-practices/AGENTS.md and docs/standards/frontend-standards.md | Candidate and mail context. No UI changes |
| Context | WI-20261219-ATS-019 and 020, WI-20261220-ATS-010 and 011, src/main/resources/schema.sql, src/salesCandidate/resources/sales-*.sql | Disposition, mixed schema and restore requirements |

## Evidence pointers

2026-12-20 KST, Windows local, dirty main 2076274. Paths in this table use `src/main/java/com/atstudio/atstudio/service/` or the equivalent `src/test/java/` tree. SHA-256 prefixes identify the reviewed files.

| File and lines | SHA-256 prefix | Result |
|---|---|---|
| B2TrialWorkGate.java 19–37, 69–113 | 4FDBEA92BC1F25CD | Inspect current schema metadata and reject visible sales tables, nonpositive registry IDs, detached owners, administrator membership and unknown sources. Offline procedures additionally require the 52 base table names. |
| B2TrialErasureService.java 50–59, 115–131, 190–208 | 1F86EFDA89B6FA35 | Guard withdrawal, replay, preview and close. Bind each owner ID with its trial key in the plan digest. |
| B2TrialRecords.java 133–215 | 11A911510126F407 | Hold claimed keys, contradictory attempts, missing or mismatched payment rows, pending corrections and linked reconciliation or settlement evidence. Match detached references to a specific owner's order or payment. Preserve zero-charge registration per PaymentCommandTransactionService.java 666 and 902. |
| B2TrialErasureGuardTest.java 55–232 | 5DE1E65074A4B5C7 | Cover a post-preview sales table, a same-count substitution, invalid IDs, an orphan, changed account identity and classification of billing records. |

## Reproduction and results

Use Java 17 and a fresh temporary directory outside the repository. For the Windows command below, `$temp` holds that directory. Its `isolate.gradle` sets `allprojects { layout.buildDirectory.set(file('<temporary-directory>/build')) }` with the actual absolute path. The local test command uses synthetic H2 databases and temporary ledgers.

```powershell
.\gradlew.bat --offline --no-configuration-cache --project-cache-dir "$temp\cache" -I "$temp\isolate.gradle" -Pb2Test=true --max-workers=2 test --tests '*B2TrialErasureGuardTest' --tests '*B2TrialWorkerTest' --tests '*B2TrialConsentIntegrationTest'
```

- Before the fixes, the guard suite failed 6 of 11 checks. Negative and zero IDs vanished from the preview. The owner substitution preserved the old plan. Mixed and substituted schemas reached later incomplete fixture SQL instead of refusing before work. A missing owner was previously rejected during preview by per-row ownership validation, but startup had no such join. The new checks require consistent refusal across these entry points.
- The initial corrected guard suite passed 11/11. After adding payment coverage, the command above passed 24/24 at 01:00 KST, comprising 12 guard, 6 worker and 6 consent tests, with zero skips or errors.
- A separate baseline comparison compiled only `git show 2076274:src/main/java/com/atstudio/atstudio/service/B2TrialRecords.java` in the temporary directory against the main output and prepended that class to the isolated Gradle test classpath. The payment test failed at line 201 as expected. An order marked DONE without any payment selected synthetic agreement 8 for key cleanup. No cleanup ran. The corrected classes passed the repeated guard and worker subsets 18/18 at 01:02. These reruns overlap the 24 tests.
- The positive cases cover zero-charge billing registration, matched subscription, upgrade and renewal payments, a refunded payment and another user's unrelated settlement. Negative cases cover amount mismatch, detached settlement by order ID or payment key, open incident by order ID, unfinished corrections and an outstanding cleanup timestamp.
- [WI012](WI-20261220-ATS-012-evidence-pack.md) owns `python -B scripts/validation/synthetic-full-restore/rehearse_b2_erasure.py` and B2TrialErasureMysqlFixture.java 169–197 and 418–459. That owner reported the final isolated MySQL pass at 01:01:43 KST following a fixture collation correction. Mixed sales, same-count substitution and administrator registry checks passed. Owners 9 through 14 remained held on replay, including a DONE order without a payment, a READY order with an attempt and a settlement referencing only the order ID. The fixture counted zero cleanup calls in this group. Only simulated independent resolution released them.

## Risks and rollback

The offline guard checks visible base table names, not column definitions, data provenance or an independent roster. A missing membership cannot be inferred from an ordinary unrelated user. Freeze DDL and writers and verify the signed-off roster, payment references, ledger and file inventory separately. The digest does not cover changes in orders or files. Normal B2 startup and withdrawal apply the mixed-schema and membership checks without requiring an exact offline archive. A held owner can already have lost session access, identifying fields and removable personal data. Payment evidence stays pending. No real provider outcome, production archive or restoration is certified.

Rollback only the WI013 changes to the four Java files and companion reports in isolation. Keep closure and provider activity paused when verification fails. Do not rewind the independent ledger or restore already erased identities.
