---
version: 1.0
last_updated: 2026-12-13
project: ATS
owner: sa
category: evidence-pack
status: stable
related_wi: WI-20261213-ATS-040
dependencies:
  - path: WI-20261213-ATS-040-handoff.md
    reason: Synthetic data transition scope
  - path: ../user/REQ-20261213-ATS-006.md
    reason: B2 TEST cutover scope
---

# WI-20261213-ATS-040 B2 data transition

[Handoff](WI-20261213-ATS-040-handoff.md) · [REQ006](../user/REQ-20261213-ATS-006.md) · [Summary](../user/WI-20261213-ATS-040-summary.md)

## Scope and findings

SA, 2026-12-13 KST. Only synthetic Windows MySQL on loopback, Java 17 and the pinned WI029 candidate. Local head 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 with unrelated work already present. No live data, server, original modification, transfer, provider call, Git write or production activation.

- [x] Compared a populated 43-table B1 source and disposable shadow through the five existing DDL scripts. The final target has 52 tables. All 73 original rows and the original 520 columns participated in the comparison.
- [x] Exercised stream-required WAV, direct MP3, hidden 221, an album, tag, license, download and the 30-member cohort. Refused active catalog drift, WAV fallback to original, hidden album entries, changed source, changed target, partial DDL and corrupted authority.
- [x] Verified 30 pending accounts, one current administrator, one excluded nonmember, unchanged grant data and no replay in both Asia/Seoul and UTC. Simulated mismatched daily usage and commit failure with the WI018 negative harness against WI029. Claims remained consumed. Both left no new membership rows. The latter retained the advanced ledger and refused normal startup.

## Reference documents

The [handoff](WI-20261213-ATS-040-handoff.md) supplies the complete injected pointers under `.claude/config/context-injection-rules.json`, sa, Tier 0 and 1.

| Tier | Input and use |
|---|---|
| 0 | docs/standards/core-principles.md, documentation-standards.md, development-standards.md and glossary.md for evidence, scope and development conventions |
| 1 | docs/policies/security-policy.md, quality-gates.md and access-control-policy.md for bounded access and verification |
| 2 | AGENTS.md, docs/index.md, ADR-20261212-001, REQ003–006, WI014, WI018, WI029, WI032, WI033, WI038. Existing SQL, b2_enrollment, b2_enrollment_mysql and synthetic-full-restore fixtures establish input provenance. No frontend edits. |

## Evidence and reproduction

All new code is in [b2_data_transition](../../scripts/deployment/b2_data_transition/). Run `python -I -S -B scripts/deployment/b2_data_transition/check.py` within the November 23–December 22 inclusive pilot window. The bridge exercises the actual KST date check. A later run must use a historical, isolated clock for this exact fixture. The harness takes no input arguments and creates a random temporary database process, user and secret. It verifies cleanup.

| Artifact | Role |
|---|---|
| guard.py | Read-only visibility and schema checks, SHA-256 per original row, enrollment and return comparisons. Whole-table DDL pins expect MySQL 8.0.45 client batch formatting. |
| PilotBridge.java | Callable maintenance-only JPA binding to the existing PilotMaintenance.runOnce. No web server or scheduled worker. |
| Fixture.java, check.py | Synthetic positive bridge run and negative tests. Do not ship these two files. check.py retains the old commit, three fixture pins, SQL hashes and WI029 JAR pin bb81652fbfc09fecc6a142a6bc54742f1b8786a5f8506254b22c24e209eb42f2. |

Logs in `build/WI-20261213-ATS-040/`. first.log failed javac on a non-ASCII comment. Specified UTF-8 and removed the comment's encoding dependency. second.log passed both normal flows, then the older negative fixture lacked the required B1 catalog and was rejected. Added that fixture row. final.log passed both zones, both negatives and cleanup, exit 0.

## Operator contract and rollback limits

1. MA verifies the actual source, release and settings, current B1 safety point and any writes since capture. Fence web ingress, app, workers, jobs, automatic restarts and all other writers before the final copy. Verify no active mutation, conversion, media, DB or backup writer. Retain the immutable B1 DB/media pair, prior service configuration and deployment identity. Use a separate writable target. Compare the media manifest separately, including unreferenced material. No source changes or broadening of visibility are needed when the selected set equals the active set. Keep both listening mode switches off for B2.
2. Supply a private schema-bound MySQL callback to guard.snapshot(query, False). Return decoded UTF-8 using batch mode without column names or raw mode, stripping terminal CR/LF. Use one isolated operator with full metadata visibility and fixed session settings. Never emit rows, hashes of personal rows, raw SQL output or secrets. Compare shadow and original baselines before applying only the five ordered, pinned files under scripts/database to the unexposed shadow. Require 44, 46, 49, 49 and 52 tables, followed by guard.compare(shadow, baseline, pristineLedger). Any mismatch stops work. MySQL DDL commits implicitly. Preserve partial state for reconciliation.
3. Preserve a distinct pre-provisioned exclusions authority and protected one-shot claim location. Verify the ledger per b2_native/b2_observe.py read_ledger, trusted parent, single link, mode 0600 and app ownership outside backups, media and releases. Check parent custody and immutable path bindings. Verify the first-use ledger independently. Never recreate it over a missing or historical authority. Verify the approved policy bundle, candidate hashes, effective JVM ZoneId, JDBC and prior process date convention. KST day boundaries use PilotAccess.dayStart and the JVM default zone. The JDBC zone alone cannot establish the right day.
4. Authenticate the separate original issuance inventory and current grant inventory under the fence. Use the two exact ASCII LF-terminated formats in PilotMaintenance.parse and the fixture. The owner verifies two independent digests, target and exclusive custody before supplying the maintenance DataSource, zone, populated approved policies, private paths, inventories and digests to PilotBridge.enroll. Run with the exact reviewed JAR and maintenance code, no web profile. Only VERIFIED_30 plus guard.compare(shadow, baseline, sealedLedger, sortedIdsTuple) permits further evaluation. Preserve the original source and verify a separate current copy of the authority before exposing a single B2 writer. Any newer candidate requires its own matching rehearsal and backup checks.
5. Before claim, seal, public exposure or B2 writes, guard.backout_check compares the unchanged B1 baseline and pristine authority. The operator must independently recheck media, exclusivity, settings and absence of exposure. The helper performs no restart. After a claim, ledger append, ambiguous commit or any subsequent write, hold both writers, retain the claim and reconcile the ledger, database, media, erasures and external effects. No automatic fallback to stale B1, truncation, re-enrollment or blind replay.

The bridge assumes a trusted owner and prevalidated arguments. This rehearsal does not install a privileged launcher, establish a field lock, prove Linux MySQL DDL equivalence, validate operational media or simulate an actual production return. WI042 receives these limits for independent review.
