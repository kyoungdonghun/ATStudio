---
version: 1.0
last_updated: 2026-12-13
project: ATS
owner: cr
category: evidence-pack
status: stable
related_wi: WI-20261213-ATS-047
dependencies:
  - path: WI-20261213-ATS-047-handoff.md
    reason: Independent cutover review
  - path: ../user/REQ-20261213-ATS-006.md
    reason: Approved TEST scope
---

# WI-20261213-ATS-047 independent B2 review

**WI046 candidate reproduced. WI051 isolated rehearsal verified by MA. Operational switch held.** B1 still served traffic. [Handoff](WI-20261213-ATS-047-handoff.md) · [REQ006](../user/REQ-20261213-ATS-006.md) · [Summary](../user/WI-20261213-ATS-047-summary.md)

## Scope and references

- [x] Review WI043–051 against the [WI042 baseline](WI-20261213-ATS-042-evidence-pack.md), reproduce exact TEST application and sender, check enrollment, message limits and recovery boundaries, and distinguish operational observations from simulation.
- [x] CR used Windows, main 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 plus existing and concurrent changes. Only this pair and a dated REQ006 addendum are CR report changes. Temporary local work and logs are in the ignored build area. No service access, production data, private contact output, real mail, provider submission, Git write or server action by CR.

| Tier | Injected pointers per .claude/config/context-injection-rules.json for cr, required tiers 0 and 1 |
|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md |
| 1 | docs/policies/{security-policy,quality-gates,access-control-policy}.md |
| 2 | AGENTS.md, docs/index.md, React guidance, ADR-20261212-001, REQ003–006, WI029/032/033/038–046, supplements WI048–051 and MA observations, all WI numbers dated 2026-12-13 |

## Gate decisions

1. **Application and interface.** The [WI046 inventory](WI-20261213-ATS-046-evidence-pack.md) reproduced all nine outputs. Release ZIP SHA-256 `648bf06c3772ddadad7354595b8591d28dfee39c847bacebe43cd33dca0b70a0`, 153 files. Independent Gradle bootJar and WI044, WI046 and WI051 copies matched at 70,622,940 bytes and SHA-256 `39825b9c50787f6874ab4a4e826f9c499e97d6f290b194d1cb2d133d036bb876`. The WI045 152-file manifest matched `1d3bddfcd688872504ca4dc0bb492b9624d1043922940c604b6c969e3f387494`. The marker, fixed-track exclusion and seven changed classes matched. See build.gradle lines 159–179, B2TestRelease.java lines 21–58 and UserService.java lines 110, 173, 284 and 474. B2 refuses LIVE and changed provider endpoints, requires bound signup, SMTP and dispatch, ignores optional company phone writes and preserves existing values.
2. **Documents.** Checked the [WI050 revision](WI-20261213-ATS-050-evidence-pack.md) by SHA-256 against its local review.json, four body sizes, three version commitments, two HTML commitments, canonical manifest digest and 2026-12-13 date. The revision under WI043/review-tpq5iea0 supersedes the earlier wording. Site notice covers everyone, additional email covers reachable members. WI050 owns the actual rendered-page, registration, reconsent and persistence tests on the local Spring fixture. WI047 checked hash metadata and synthetic binding and routing, without rerunning the private preview. This remains REVIEW_ONLY. Confirm the actual opening date, operational statements, contact and versions, compare the approval digest independently and check both published pages and effective signup responses. Only 01 and 02 get public static routes. 03 is the required collection consent and 04 is optional. See scripts/deployment/b2_policy/{bind,prepare}.py and b2_release_check/public_routes.py.
3. **Mail.** [WI046](WI-20261213-ATS-046-evidence-pack.md) sender ZIP `d89b841b6dd8d5af96f17b3636835ad2c11007f8942702a5108107399aed77f3` binds the rebuilt JAR and both submit classes. Use policy_046.bindings and the packed relay together. runtime.overlay alone keeps campaign dispatch off. The trial permits account, billing and administrative notices. CampaignService, CampaignAudience and CampaignDelivery block advertising, as do the revised relay and Java entry for type 25. The new ledger checks 500 reservations per KST calendar month and 15 per lowercased address per KST day across kinds, including unknown outcomes. Keep one sender and preserve its ledger, unresolved reservations and separate alerts. This proves application limits only. Other senders and provider usage are separate. The audience query can count verified reconsenting pilot addresses ending in .invalid. The relay refuses those addresses before a reservation, so campaign counts cannot establish receipt. CampaignDelivery.java catches mail failures as UNKNOWN. Check actual reachability and outstanding records before relying on a closure campaign.
4. **Credential custody.** [WI048](WI-20261213-ATS-048-evidence-pack.md) local mock tests passed. MA confirmed enrollment of the approved TEST pair under host-bound encryption, followed by a separately pinned fresh successful verification, exit 0. The running B1 service does not demonstrate B2 credential consumption. Require the WI052 consumer and effective service bindings to pass separate review. Remove the verified trial-only credential at closure under the approved plan.
5. **Migration and return.** [WI049](WI-20261213-ATS-049-evidence-pack.md) protects all 38 original counters on a distinct empty server. [WI040](WI-20261213-ATS-040-evidence-pack.md) with the WI044 JAR verifies 30 pending pilot memberships and unchanged grants. A cutover needs continuous exclusion of writers, workers, automatic starts and ingress, a verified current B1 DB and complete media pair, both authenticated inventories, a protected independent ledger, the shadow copy, VERIFIED_30 and a second sealed ledger and row/counter comparison. B2TrialWorkGate.verifyStartup checks agreement with the ledger. It does not establish completion of the 30-person migration. A first-use empty ledger and matching empty DB head are also valid in a synthetic lab. Do not use boot success as an enrollment receipt.

## MA operational observations on December 13 KST

MA reported a matching B1 43-table structure and 38 counters, 30 matching pilot grants with non-receiving test addresses, 212 tracks, the same 210 selected and active IDs, inactive 221 and zero PREPARED. These aggregate observations precede any fenced final copy. [WI038](WI-20261213-ATS-038-evidence-pack.md) separately reconciled 15 recovery points and retrieval of the added B1 point. Its restore_verified flag remained false.

MA verified the four original tool pins against package records and staged the exact WI051 lab. During 11:37–11:39, check returned READY, one run completed VERIFIED in 49.45 s and inspect agreed before retirement. The earlier review flagged that 1,100 s maximum run time exceeded the remaining access window. The reported elapsed time is one observation. Nine samples, continuity, cleanup and unused true, blockers and reset list empty. One Tomcat pause and one wake self-connect were blocked. The scratch input was absent. MA retired the digest-matched lab under lock and rechecked the retained pair.

| WI051 record | SHA-256 |
|---|---|
| Entry | 46cc5b8cc5d9cc80f7e56c12541fb3806243b80daaa27b42347ceca8d32a9fe8 |
| Synthetic lab | 7e9834d140dcf884fe381a067d0d4c23bc2f416f7e6e5a7a5bbb3ac917a83128 |
| Claim | e4a5872f4c0176beb453b5337cbf46c3aa4e2f456f1ffc6913bee46dc758ed5b |
| Result | 687470f8aebbc4264aba62d91dc2f9170ea32a1ce6a7f00fb7f3eea5ace0a796 |

B1 app and DB identities remained unchanged. MA observed HTTP 200 for 20 catalog items and 206 for 256 MP3 bytes, range 0–255. The restricted relay and separate operator alert remained active. The disabled trial-app exit 143 was historical. WI051 covers isolated synthetic data, with its prior inert fixture worker. The new WI046 backup worker was checked locally only. No B2 publication, actual enrollment, real recovery, scheduler change, live mail test or payment occurred in this review.

## Local reproduction and results

Logs under `build/WI-20261213-ATS-047/`. Run from repository root with original ignored dependencies intact. The local check.gradle redirects output and working directory to reg and selects the seven suites below. Copy only src/b2Test/resources/atstudio-b2-test to the same relative path under reg before the release guard test. Python commands use `python -I -B -S`.

| Command or path | Result |
|---|---|
| `./gradlew.bat -I build/WI-20261213-ATS-047/check.gradle -Pb2Test=true --offline --max-workers=2 --no-daemon --console plain test bootJar` | 138 passed, zero failures, errors and skips. Release guard 27, erasure guard 5, worker 6, campaign 3, billing notice 12, pilot access 7, user service 78. See gradle.log and reg/test-results/test. |
| `scripts/deployment/b2_release_check/release_046.py --check` | Rebuilt and matched nine outputs, check046.log. Initial scalar flag splat was rejected at option parsing, release_046.log. |
| `scripts/deployment/b2_release_check/{test_release,test_enroll_test,test_mail_046,test_worker_046}.py` individually | 6, 10, 8 and 4 passed respectively. Worker included 42 inner checks. Java dry and loopback used a fake sink. |
| `scripts/deployment/b2_policy/test_bind.py` | 9 synthetic tests passed. |
| `scripts/deployment/b2_data_transition/test_shadow.py` | Two disposable MySQL instances, 67 synthetic rows, 43→44→46→49→49→52, 38 counters with gaps, target and fence refusals, claim reuse and drift refused, source preserved, cleaned. |
| `build/WI-20261213-ATS-044/bridge-recheck.py` | 73 synthetic rows. UTC and Seoul, 30 pending, administrator preserved, outsider excluded. Abort and usage drift each retained claim with no enrollment. Replay, forged seal and early acceptance refused. Cleanup passed. |
| `scripts/validation/verify_b2_wi051.py --check` then `--tests` | 14 inputs, nine fixture members, four units, 30 negative checks, nine clock bounds, 58 tests passed. Unsupported --verify stopped at argument validation. The WI035 entry uses WI031/lab.zip. An initial WI035/lab.zip lookup failed. Independent nested ZIP comparison to the correct input confirmed only app.jar and cascading pins changed. |

Additional offline probes used Python stdin. Recompute the WI050 report digest excluding its digest field in canonical sorted compact JSON and compare the six files against their recorded hashes. Three guard.backout_check cases rejected before query on consumed or unknown claim and changed ledger. First rollover probe changed only the simulated clock, leaving a future fixture timestamp and triggering cooldown. See independent.log. With test_mail_046.NOW and Package clock both set to 2026-12-31 23:59:59 KST, seed(499) reached 500 and a further kind was refused. At +1 second, force a fake submit timeout. The January ledger contained exactly one unknown. Repeating that event and using an uppercase address with another kind both required reconciliation. One mock submit, cleaned, rollover.log.

## Rollback and follow-up

Keep B1 unchanged and retain candidate and receipts. Before any claim, write or exposure, revalidate original identity, schema, counters, media, settings, independent pristine authority and the absence of other writers. guard.backout_check covers only part of that evidence. After a claim, seal, uncertain commit, exposure, withdrawal or write, keep both writers stopped and reconcile the latest authority, data, media, cleanup queue and all external effects. Never restart stale B1, discard a claim, reset the ledger or replay enrollment automatically. WI052 and WI053 feed WI054. REQ006 remains open.
