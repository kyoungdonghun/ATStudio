---
version: 1.0
last_updated: 2026-12-13
project: ATS
owner: cr
category: evidence-pack
status: stable
related_wi: WI-20261213-ATS-054
dependencies:
  - path: WI-20261213-ATS-054-handoff.md
    reason: Independent follow-up
  - path: ../user/REQ-20261213-ATS-006.md
    reason: Conditional trial switch
---

# WI-20261213-ATS-054 independent readiness review

**Hold interruption and cutover. Keep B1 running.** The approved timing permits an outage after verification. Data protection and recovery prerequisites remain open. [Summary](../user/WI-20261213-ATS-054-summary.md) · [Handoff](WI-20261213-ATS-054-handoff.md) · [REQ006](../user/REQ-20261213-ATS-006.md)

## Scope and references

- [x] Independently review WI052, WI053 and WI055–057, their guards, local evidence, backup compatibility, rollback and current operating observations. Follow [WI047](WI-20261213-ATS-047-evidence-pack.md) for the candidate, policy and mail-limit checks. No change to that reference.
- [x] CR used the local Windows worktree on main 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 with existing and concurrent changes. CR authored only this report pair, a dated REQ006 entry and disposable checks under ignored build output. No live access, private credentials, mail, provider call, server or Git changes by CR. Synthetic MySQL used isolated roots, random ports, loopback and throwaway accounts. No operational media or member records entered those checks.

| Tier | Injected inputs per .claude/config/context-injection-rules.json for cr, required tiers 0 and 1 |
|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md |
| 1 | docs/policies/{security-policy,quality-gates,access-control-policy}.md |
| 2 | AGENTS.md, docs/index.md, React guidance, ADR-20261212-001, REQ003–006, WI029/032/033/038/047/048/052/053/055/056/057 from December 13, related WI040/044/046/049 and MA observations |

## Operational evidence from MA only

MA reported the following for December 13, 11:40–11:47 KST, without stopping B1.

- The live DB was on loopback 13306. Port 13316 was unused. MA did not identify a suitable SELECT-only account. The historical backup account had writes. No B2 database or exclusion authority had been installed. The existing app unit requires the B1 database and explicitly grants writes to both old media paths.
- The unfenced guard snapshot counted 43 tables and 2,941 rows. The same 210 tracks were active and selected among 212, with 221 inactive. No unfinished storage mutations. A read first used the nonexistent storage_mutation_journal and returned MySQL 1146. MA corrected it to storage_mutations. No write resulted.
- Public media counted 423 files totaling 10,332,046,007 bytes. The private root contained one 118-byte file. No later change time was observed against WI038. Counts and timestamps cannot prove byte identity, binding validity or a frozen snapshot.
- MA checked the 15,957-byte candidate with nginx -t using the pinned renderer, a temporary PID and access logging suppressed in a separate configuration. No warnings, no running configuration change or reload. The trial sender ledger was absent. A separate operator ledger showed one accepted December request. This cannot establish provider free balance. The encrypted WI048 TEST pair verified again.
- At 11:47 app, DB, nginx, restricted relay and operator identities remained stable. Catalog HTTP 200 and a 256-byte audio range HTTP 206 succeeded. The existing timer was active without a next run. MA closed the SSH operator session and reported no transient files. This does not establish future access or new scheduling.

## Independent checks

Reproduction uses Python with `-I -B -S` from the repository root. CR logs and supplemental harnesses are under `build/WI-20261213-ATS-054/`. WI053 depends on the real KST pilot window and pinned earlier local build inputs.

| Check | Independent outcome |
|---|---|
| [WI052](WI-20261213-ATS-052-evidence-pack.md) · `scripts/deployment/b2_release_check/test_launch_052.py` | 9 passed. Additional repinned root DB user, placeholder password and short JWT rejected. WI052 guest 04 input pins, exercise and result SHA-256 90a767a8514dce7426b6177664a7cc2cab2dceb2dbe388688792d66119a4f621 matched. Rechecked both refused starts with status 78, the positive handoff and old media refusal. See test_launch.log and isolated.log. |
| [WI053](WI-20261213-ATS-053-evidence-pack.md) · `scripts/deployment/b2_data_transition/test_replay.py` | 82.76 s. Six disposable DB instances in sequence, at most two together. Missing or changed dumps, fallback, pre-seal DB with later seal and stale head refused. Initial admission preserved 30 pending, later replay removed exactly one withdrawn person and repeated with zero removals. Restored data matched the post-withdrawal dump, 29 pilots pending, 38 original counters preserved. See replay.log. |
| `build/WI-20261213-ATS-054/zone.py` | Supplemental compatibility check. Compile temporary copies of Fixture.java and ReplayFixture.java changing only the JDBC suffix to WI052's Seoul, UTF-8 and zero-date options. Same pinned WI044 JAR, random loopback endpoints and isolated schemas. All replay results matched, including stale-pair refusal against an independent head. Cleanup passed. See zone.log. |
| [WI055](WI-20261213-ATS-055-evidence-pack.md) · `scripts/deployment/b2_data_transition/test_relay.py` | 34.4 s including cleanup. Original, relay and target used distinct UUIDs. 68 rows, 43→43→52 tables, 38 counters. Insufficient scope, wrong UUID and stale expected state refused. Only the relay held the synthetic readers. See relay.log. |
| [WI056](WI-20261213-ATS-056-evidence-pack.md) · `scripts/deployment/b2_release_check/test_build_056.py` | 6 passed including the WI044 StorageContinuityGuard class and WI046 observer checks. `build/WI-20261213-ATS-054/paths.py` reproduced both guest artifacts, checked five invalid path pairs and eight simulated storage failures. The only two changed argv fields were public and private media. The packaged observer accepted 22 app properties and all five expected writable paths matched. See unit.log and paths.log. |
| [WI057](WI-20261213-ATS-057-evidence-pack.md) · `scripts/deployment/b2_data_transition/test_bounded_relay.py` | Final relay and test digests matched WI057 before and after. 2,941 synthetic rows, 520 original columns, 38 counters, two lower counters corrected. 1 MiB held with both targets empty. 4 MiB carried 2,585,472 bytes. Authority, fence before and after claim, output limit, altered inputs, login override, broad grant, stale expected state and replay all refused. See sealed.log. |
| `build/WI-20261213-ATS-054/encoding.py` | SQL NULL, empty string, literal NULL, Hangul, quote and control bytes distinguished. Exact size accepted. Twelve invalid or over-limit variants rejected. See encoding.log. |

The earlier WI057 revision took 49.08 s in bounded.log. The final independent run measured 50.73 s setup, 2.99 s capture and negative controls, 31.04 s migration and comparison, 87.25 s total with shutdown. Another disposable rehearsal overlapped. The fixture matches the field row count only. Most additional rows are synthetic settings. Neither these timings nor the separate WI057 author's timing predict a VPS outage.

## Findings and operational limits

1. **Handoff and health.** The WI052 drop-in masks the old roots but cannot remove the old unit dependency. Never apply it to B1. WI056 supplies a full replacement base under the same app unit name. Its dedicated database dependency and JDBC port 13316 do not prove server UUID, schema, grants or database availability. Reconfirm effective unit, drop-ins, operator pins and separate non-Toss settings. Confirm the WI048 credential is attached exclusively to the approved B2 consumer. Rechecked the WI056 guest 03 result SHA-256 `70aa9b23f19490f4bf207f25311d3c52021c93dae4d376ecca1c034f6d29ed53`, matching eight local input hashes and exit 0, 151.5 s, no residual files. That guest used the exact JAR as a pinned file and substitutes for Java and the DB. A missing DB service failed the start command. With the old marker or an unwritable path, start returned 0 but the launcher exited 78 without the child. Check actual PID, unit state, bound DB, application readiness and HTTP results before routing. CR reviewed both guest receipts and did not rerun QEMU.
2. **Media and transfer.** Require complete source and destination inventories and exact file hashes under uninterrupted exclusion of ingress, app, workers, automatic restarts and backup writers. No aliases, linked leaves or hidden source mounts. Preserve the entire B1 tree. Classify the private file by verified identity. Bind a fresh B2-only private marker, mailbox and continuity state as specified in WI056. Never overwrite B1 controls or reset a prior attempt. The launcher checks directory identities, permissions and initial state. Parent identities alone do not prove content isolation. Match the actual nginx routes, Java ownership and backup view to the new paths.
3. **Data.** Use the [WI057 adapter](../../scripts/deployment/b2_data_transition/relay.py) only with protected distinct endpoints, trusted tools, metadata visibility, fresh claim directories, a true continuous fence and an independently authenticated authority. Source read-only sessions do not stop other writers. The restricted SELECT reader lives on the isolated relay. No need to duplicate database credentials or change legacy grants in the demonstrated flow. The temporary relay contains sensitive application rows. Establish custody and disposal before transfer. Enforce the measured byte cap, overall deadline and resource budget separately. The 90-second client timer applies per command. Recheck the active partial_revokes setting, all rows and counters, then actual issuance and grant digests, KST usage, VERIFIED_30 and independent sealed ledger before further steps.
4. **Recovery.** A stale DB and its matching stale exclusion ledger passed local startup in both replay runs. A trusted later head refused that combination. See B2TrialWorkGate.java verifyStartup, B2TrialErasureService.java lines 115–133 and ReplayFixture.java. The latest complete exclusion history needs independent retention outside the failure domain, including changes after any backup. Immediately after committed admission and before exposure, preserve a verified point covering the actual B2 identity keys, every current counter, data, media and corresponding configuration. Prove a quarantined restore and recheck all post-snapshot changes, cleanup and unknown operations. The seal alone cannot reconstruct random membership keys. WI053 tested no subsequent assignments, file work, outside provider effects or site loss. The 15 B1 points precede admission.
5. **Backup compatibility.** Verified all 22 module commitments inside the WI046 daily ZIP. In that archive b1_cutover.py lines 37–44 and 84–92 require the exact 14+1 list plus recognized daily successors. An ad hoc initial B2 point added to the same repository would change that list. Use separately authorized storage or a reconciled and requalified baseline. b2_units.py lines 48–52, 70–79 and 88–89 limit egress and define seven evening windows. The worker cannot assume access to the app's general loopback TCP endpoint. Validate a dedicated local DB connection such as an approved socket, service identity baseline and actual paths separately. b2_observe.py lines 273–324 and 570–599 check the signed observation, ledger, continuity and source. An evening observation cannot guarantee later withdrawals. No timer or new capture was authorized by this review.

## Rollback and follow-up

Keep B1 operating while these conditions remain open. Withhold the new service, routes and sender. Before a claim or B2 exposure, verify the untouched B1 database, media, configuration, counters, independent authority and absence of competing writers before any return. Following any claim, seal, ambiguous commit, exposure or B2 write, hold both writers and preserve all evidence. Reconcile exclusions, membership keys, content, subsequent writes, queues, billing and delivery effects in isolation. Never replay a consumed request, restore an obsolete pair directly or start a stale B1 writer. Require a verified recovery path, final approved dated documents, actual service and relay configuration and post-switch checks to close REQ006.
