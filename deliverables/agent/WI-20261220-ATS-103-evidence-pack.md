# Evidence Pack · WI-20261220-ATS-103

## Summary

RE reviewed original 16 and 17 on Windows, 2026-12-20 22:27 KST. The last browser JAR differs from current compiled output and the synthetic projection has weaker payment checks than trial erasure. Original 18 remains on HOLD.

## Scope / DoD Check

- [x] Compare past acceptance, current artifacts, migration assumptions and recovery controls.
- [x] Separate proposed synthetic work, operational evidence and decisions. Report to WI-104 under [REQ-031](../user/REQ-20261220-ATS-031.md). Local 15 through 19 are subdivisions of original 14.

## Reference Documents

[Handoff](WI-20261220-ATS-103-handoff.md) injection per `.claude/config/context-injection-rules.json` line 55, re, reliability review, required tiers [0].

| Tier | Injected inputs | Purpose |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md | Scope and evidence |
| 1 | docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md | Boundaries and version identity |
| 2 | docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md | Decision entry and reporting |

## Evidence Pointers

Only this pack and the [Korean summary](../user/WI-20261220-ATS-103-summary.md) were added. The November entry is historical. December [WI-049](WI-20261220-ATS-049-evidence-pack.md), [WI-095](WI-20261220-ATS-095-evidence-pack.md), [WI-097](WI-20261220-ATS-097-evidence-pack.md) and [WI-100](WI-20261220-ATS-100-evidence-pack.md) distinguish Linux RESTRICTED, local Chrome JOURNEY and subsequent service tests.

### Original 16

1. [WI-019](WI-20261220-ATS-019-evidence-pack.md) restored 62 tables, 28 synthetic rows and six files against candidate JAR 4114bd9a… after correcting a false success on missing data. [sales_roundtrip.py](../../scripts/validation/sales_roundtrip.py#L109) dumps one candidate schema, stages generated audio and a private marker, then checks files and data before boot. [RestrictedSales.java](../../src/salesRelease/java/com/atstudio/atstudio/config/RestrictedSales.java#L247) requires both reserved and receipt, a matching ats11b_control.launch row, exact release, DB name and server UUID, fixture principals and no pending storage work. Lines 102–111 and 165–181 disable jobs and capture control and use temporary keys. A restart does not establish billing key continuity.
2. Freeze the synthetic release after a purchase and new activity. Compare all 62 tables plus control, DDL, sequences, launch files, both storage trees, recording generation, closure authority, entitlements, counters and queued effects. Test missing, reordered and interrupted receipts, different server UUID, key unavailability, changed release, older snapshot and post-launch writes. Keep mismatch on HOLD and establish independently authorized lineage before accepting a replacement. Never edit completion markers to boot. Measure restoration separately from capture.
3. [WI-020](WI-20261220-ATS-020-evidence-pack.md) covered 28 tests and 128 simulated presence combinations. [sales_watch.py](../../scripts/validation/synthetic-full-restore/sales_watch.py#L98) stores seen points, manifests and journal in memory and requires finish to close trailing gaps. Test restart, replay, stale receipts, independent deadlines and a missing final tick using persistent synthetic evidence. [WI-049](WI-20261220-ATS-049-evidence-pack.md) records MA observations of Dec 13–15 and 19 PC receipts, Dec 16–18 failure before transfer and no next trigger observed Dec 20 after cancellation. No current scheduling or stored point assertion. Actual sales monitoring needs independent always-on hosting, cost and retention approval, single task ownership, missed-run alert receipt and seven real dated outcomes.
4. Dec 19 B2 observations include [one 429 at ten requests · public summary](../../docs/registry/git-checkpoint-20261223.md#december-19-b2-request-tests), [720 successful requests in 30 minutes · public summary](../../docs/registry/git-checkpoint-20261223.md#december-19-b2-request-tests), [228 on two networks · public summary](../../docs/registry/git-checkpoint-20261223.md#december-19-b2-request-tests) and [isolated restart](../user/WI-20261219-ATS-016-summary.md) at 25.084 s for Java and 31.658 s for coordinated DB and app. [WI-046](WI-20261220-ATS-046-evidence-pack.md) took 32.03 s for a restricted Linux trial. None sets a sales capacity or restoration target. [Mixed load](../../scripts/validation/mixed-load/local_target.py#L63) seeds a subscription. Extend local synthetic coverage with concurrent checkout, browsing, range playback, licensed delivery, administration and mock workers. Record transfer, latency, resource peaks, errors, queue ownership and duplicate effects. Stop on 429, unexpected writes, health loss or budget exhaustion. Live limits and recovery objectives require a decision.

### Original 17

1. [B2TrialErasureService.java](../../src/main/java/com/atstudio/atstudio/service/B2TrialErasureService.java#L99) commits closure before per-owner work. Check zero held owners and pending files. Offline replay takes an independently trusted head. Only tests call closeTrial in the searched tree. [WI-022](WI-20261220-ATS-022-evidence-pack.md) records MA replay with and without restic, complete file comparison and independent closing bytes. [WI-035](WI-20261220-ATS-035-evidence-pack.md) separately tested ID high water, interrupted launch and one-time counts. [sales_journey.py](../../scripts/validation/sales_journey.py#L203) selects the newer release and reuses projection. [rehearse.py](../../scripts/sales_migration/rehearse.py#L100) directly seeds closure, fixed head, retirement and reconciliation flags, then adds a fixture user after transfer. This leaves the handoff between actual closure and projection unproved.
2. [project.py](../../scripts/sales_migration/project.py#L147) checks 52 to 62 tables, roster, pending states, stored data and file digests before reserving. Lines 163–166 omit the residual fingerprint and cleanup start checked by [B2TrialRecords.java](../../src/main/java/com/atstudio/atstudio/service/B2TrialRecords.java#L148), as well as processing timestamps, contradictory failed approvals and DONE orders lacking matching payment evidence. [schema.sql](../../src/main/resources/schema.sql#L476) allows these independent columns. This is a static discrepancy. No operational row was examined.
3. Add isolated cases with a retained synthetic admin and a cancelled or expired agreement containing each residual separately. Include conflicting terminal orders and a clean control. Refresh reviewed source digest and sequences for each fixture so drift cannot mask the missing check. Require refusal before reservation, copy or launch. Preserve the historical [11C pins](../../scripts/sales_isolation/pack.py#L14) when versioning the new checks. Bridge genuine synthetic closure to the [table matrix](WI-20261220-ATS-026-evidence-pack.md). Treat non-admin survivors, unreviewed settings or price changes as disposition questions. Check removed track 221 on old snapshots, retained media, owners, codes and links. Never erase business records to satisfy a fixture.

## Commands & Outputs

Read-only git branch --show-current and git rev-parse HEAD returned main 207627434fa350a8908f9d4eb02d1115a9ce9496. git --no-optional-locks status --porcelain showed 1,418 entries during the shared review. Used Get-Content, Get-FileHash, rg and Python -B with zipfile and hashlib. Reproduce the observed class comparison from the repository root with Python -B.

```python
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
p = Path("build/sales-journey18-java")
jar, = (p / "libs").glob("*-sales-release.jar")
print(sha256(jar.read_bytes()).hexdigest())
with ZipFile(jar) as z:
    print(z.read("BOOT-INF/classes/atstudio-sales-release-id"))
    names = sorted(i for i in z.namelist() if i.startswith("BOOT-INF/classes/com/atstudio/") and i.endswith(".class"))
    disk = lambda i: (p / "classes/java/main" / i[17:]).read_bytes()
    print(len(names), sum(z.read(i) != disk(i) for i in names))
    for read in (z.read, disk):
        print(sha256("".join(sha256(read(i)).hexdigest()+"  "+i[17:]+"\n" for i in names).encode()).hexdigest())
```

JAR 98f31dcac6efbce27ea677c12a1daef75b47a3b5174b4e9f81f28fd53ae770dd, ats-local-18-20261220. All 793 classes present, 25 different bytes across PaymentCommandTransactionService (14), RecurringRenewalService (3), BillingNotices (2), OrderEvidence, RenewalNoticeService, SalesLicenseEvidence, SalesOrderEvidence, BillingChargeResult and ChargeVerification. Aggregate JAR classes 56d0c5e03c3967ab1eaafa9a9c7654d0034d44718bc53e72d6cdec7cd14a63e1, disk bc7659eff5699afd328e95b43ca1b27c83160a8dcd2d245c2c6966baf427c57c. Byte comparisons against BOOT-INF/classes matched schema.sql, seed.sql and the three sales DDL resources. WI-095 recorded equality earlier. WI-100 explicitly did not rebuild the boot JAR. Rebuild and verify the paired web, routes and schema before accepting new runtime results.

## Tests

Static and artifact comparisons only. No builds, runtime tests, remote access, backups, scheduler changes, real payments, mail or Git writes by WI-103.

## Risks / Rollback

Withdraw only these two reports to undo the review. Before irreversible work require unchanged authority, data and job ownership for a B2 return. After erasure permit only cleaned compatible recovery. After sales activity preserve new records and reconcile uncertain provider outcomes before reopening. Closing date, notices, retained data, media approval, final migration and external actions remain separate decisions.
