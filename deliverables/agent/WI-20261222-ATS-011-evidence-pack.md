# Evidence Pack: WI-20261222-ATS-011

## Summary

An independent local review reproduced duplicate VPS backup submissions, an unrestricted connectivity event, avoidable recipient holds and an early failure acknowledgement race. The corrected relay passed 34 offline tests on the WI010 worker.

## Scope / DoD Check

- [x] Compare effective producer, release, legacy ledger and monitoring contracts.
- [x] Exercise historical claims, two routes, restarted processes, interrupted writes, result reconciliation and actual Spring MIME with synthetic input.
- [x] Retest changes against the common offline distribution. Preserve prior evidence, deployed code, binaries, operations and schedules.

## Reference Documents (Tier 0-2)

[Handoff](WI-20261222-ATS-011-handoff.md) under [REQ004](../user/REQ-20261222-ATS-004.md). Role qa-integ, independent integration review. Context rules in .claude/config/context-injection-rules.json.

| Tier | Documents | Reason |
|---|---|---|
| 0 | docs/standards/core-principles.md, development-standards.md, documentation-standards.md, glossary.md | Scope, Python and reporting standards |
| 1 | docs/policies/security-policy.md, quality-gates.md, access-control-policy.md | Synthetic state, no external side effects |
| 2 | docs/index.md, docs/templates/eval-report-template.md | Decision context and regression evidence |

The [design](../user/WI-20261222-ATS-003-summary.md), [prior implementation](WI-20261222-ATS-008-evidence-pack.md) and [worker contract](../../scripts/nhn_mail/README.md) define the baseline.

## Evidence Pointers

| Observation | Correction and evidence |
|---|---|
| Before changes a synthetic 22 sent through independent B2 and OPERATOR instances produced two submissions. A changed 26 event also submitted. Compare [backup producer](../../scripts/deployment/backup/alert_delivery.py), [probe](../../deploy/single-vps/operator-mail/operator_mail.py) and [control](../../deploy/single-vps/operator-mail/control.sh). | [vps.py](../../scripts/nhn_mail/vps.py) prepare_backup, PROBE and reserve. A single offline SQLite transaction pins the sole new 22 owner in both ledgers, imports the other route's accepted 22 hashes for acknowledgement and refuses unresolved peer history. The fixed probe cannot be replaced by a new key. The sender identity includes an endpoint upstream, so match prior windows separately before changing producers. |
| [Release transforms](../../scripts/deployment/b2_release_check/release_046.py) retain the [legacy counter rules](../../deploy/single-vps/restricted-mail/relay.py). Legacy status checks omit rejected and refused. SMTP 10 s in application.yml can expire before the worker. | vps.py wire, B2_OVERLAY, reserve and deliver. New requests retain the historical three status values. nhn_attempt records specific outcomes. The 45 s read-timeout gate covers the worker and normal SQLite waits. Effective runtime verification remains a deployment prerequisite. |
| [UserService](../../src/main/java/com/atstudio/atstudio/service/UserService.java) retains the typed address. Uppercase domains failed local admission. An embedded tab in a billing template passed validation and consumed a claim with a synthetic refusal. | [vps_smtp.py](../../scripts/nhn_mail/vps_smtp.py) parse_message and validate require the exact envelope, strict UTF-8 and supported template structure. Only the domain is lowercased for provider work. New claims enforce 100 characters. Existing accepted long-address fingerprints remain acknowledgeable. Administrator pins and the generated Gmail policy remain in force. |
| An early lookup could prevent a matching submission acknowledgement. Ignored SQLite writes could be mistaken for durable progress. The first approval implementation blocked two distinct approved replacements for the same address, independently reproduced by MA. | vps.py deliver, lookup and review_refusal check affected rows, preserve matching lookup identifiers and keep SST7 open for definitive reconciliation. Each explicit refusal or SST3 requires investigation and an approved new fingerprint. Only after all open holds have reviews can any one pending approved replacement proceed. Unknowns cannot be released this way. MA also confirmed the two-event correction. |

Regression sources are [test_vps.py](../../scripts/nhn_mail/test_vps.py) and [test_vps_mime.py](../../scripts/nhn_mail/test_vps_mime.py). [VPS.md](../../scripts/nhn_mail/VPS.md) covers handoff and restore conditions. [User summary](../user/WI-20261222-ATS-011-summary.md).

## Commands & Outputs / Tests

2026-12-22 KST, Windows local, Python 3.14.3, JDK 17.0.12. Branch main at 207627434fa350a8908f9d4eb02d1115a9ce9496 with existing working-tree changes. The candidate in scripts/nhn_mail was untracked. No Git writes. Commands from scripts/nhn_mail:

- The initial `python -B -m unittest test_vps test_vps_mime -v` run passed 33 tests in 27.106 s. MA then identified a race that this run had missed. On that candidate (vps.py SHA-256 AB285B6FE93429B095B41F245D3CA1236D0A590C162A87795326CC13693CAB89), `python -B -m unittest test_vps.Tests.test_early_failed_or_unauthenticated_lookup_blocks_initial_smtp_success` reproduced two failures. The in-memory SMTP handler returned 250 after an SST3 or SST7 lookup completed before a matching submission response.
- The finalization transaction now reads the stored delivery result and retains submission acceptance, request ID, sequence, code and claim. The legacy status stays unknown and the initial and repeated SMTP responses are 451. A later SST2 can resolve SST7 without a second submission. An SST3 stays held for an explicitly approved new event. Five focused tests passed, followed by the full `python -B -m unittest test_vps test_vps_mime -v` run with **34 passed in 27.749 s**, no skips. Counts overlap.
- The Spring test compiles the current application billing and campaign renderers, the campaign Kind declaration, and extracted auth template methods. It produces 16 MIME messages, including nested authentication MIME, both restricted billing destinations and two large Korean notices. The reset and privacy messages also reach the offline Java worker. No Spring context, listener or external API runs.
- MA separately reported 17 synthetic accepted fingerprints after repeated application-template submissions and one marketing refusal. These are overlapping observations and excluded from the count above.
- `Get-FileHash ../../build/WI-20261222-ATS-010/dist/nhn-mail.jar` returned SHA-256 6EEBDC7F39654F18C85F2B50976F781AB45E07062C56B7899BD40C71621E1BEB. Final vps.py SHA-256 C7E8A2BBC960F3197B71F40646C4248EE6F0638B815DD6E9A34E22A3B733D047 and vps_smtp.py SHA-256 2C84E13692F115211A6E4420ABD84C50F0972E60A6A7E07D2B1C551B14EEDAF4.

## Risks / Rollback

The checks use temporary SQLite files, synthetic inputs, in-memory SMTP and a fake HTTP exchange. No private configuration, real recipient, external request, payment, service or scheduled task was accessed. No deployed policy, client timeout, external provider behavior, delivery or native restore is verified. A trusted caller must stop prior writers and link changes, verify active configuration, reconcile independent backup windows and ledger freshness, then record the route decision and any explicit future-event approval. A stale same-route snapshot still requires independent detection. Rehearse packaging and restore separately before activation.

Withdraw the local candidate without modifying historical artifacts. For any later installation, hold delivery and preserve all ledger tables, approvals, attempts and usage until compatibility and reconciliation are verified. Never reverse a claim to re-send. No successor WI in this handoff.
