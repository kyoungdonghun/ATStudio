# WI-20261213-ATS-070 | B2 TEST host sequencing

[REQ006](../user/REQ-20261213-ATS-006.md) · [Handoff](WI-20261213-ATS-070-handoff.md) · [Korean summary](../user/WI-20261213-ATS-070-summary.md)

## Summary and scope

SA, 2026-12-13 KST. Implemented one guarded host controller. Tested order and failure behavior locally with synthetic dependencies, the real WI067 orchestration and its modeled host. No live operation, provider interaction, production credentials, Git command or unrelated file edit.

- [x] [cutover.py](../../scripts/deployment/b2_cutover_host/cutover.py) SHA-256 `bcc453673b3875f68bdf8895ef1372321c6cb2dddcf4a3657e444d6e7731150b`. Fixed approval value, helper and DDL digest checks, source manifest and volume budget, nonblocking exclusive lock following the existing backup protocol. Held descriptor and current path identity are compared throughout. New directories and claims are exclusive. No installer CLI.
- [x] Stage WI067 while B1 still serves. Require WI063 code checks, current policy day, WI065 provisioning, login binding, SMTP hop, and independent WI069 source inventory. Stop B1 services, verify complete fence, copy and verify WI069 media, perform WI065 transition, check issuance under the fence and enroll. Only the untouched pre-admission scope can restore through the previous service controller. Interrupted partial stops, consumed claims, ledger changes or a missing independent safe-to-resume result require inspection.
- [x] Capture WI060 DB and all WI058 payload roots. Stage inactive B2 bindings. Invoke the WI071 owner. Its replay callback requires a distinct returned DB folder and current independently verified authority, copies exact restored media and the original sealed authority to WI063 isolated roots, calls WI065 replay, rechecks WI069 media, stops both auxiliaries and then permits witness completion. OPEN is consumed once, externally, before activation. The local callback only checks that existing receipt and completed replay plus current DB authority and live ledger. No recursive service fence probe inside the OPEN callback.
- [x] [test_cutover.py](../../scripts/deployment/b2_cutover_host/test_cutover.py) SHA-256 `c75dd0263b21685dd46c0a34a2a4d97cfc39f754e0ea6f1a5b49597bb9636785`. Reuses WI067 synthetic state, renderers and fixture artifacts. Tests never open a network, acquire a real operations lock or start services.

## Reproduction and results

Run `python -I -S -B scripts/deployment/b2_cutover_host/test_cutover.py` with the local WI046, WI056 and WI063 build inputs plus normalized original DDL. Evidence is under build/WI-20261213-ATS-070.

- initial.log records thirteen passes and one expected-metadata mismatch in the synthetic copy test. A default Windows test file appeared writable to others by POSIX mode. Marked only that test source read-only. The field guard remained unchanged. The targeted Unit.test_copy then passed.
- verified.log records all fourteen tests passing in 4.608 seconds. The ordered path included the real service state machine through staged, stopped, migrated, admitted, captured, bound, replayed, witnessed and active. Tests covered missing approval, escaped paths, byte and fence failure on copy, disk refusal at 62 GiB and acceptance at 75 GiB for a synthetic 11.04 GB input on a common volume, pre-claim return, denied return, failed enrollment after claim, post-seal interruption, failed replay, skipped and repeated replay, invalid epoch and application start failure with quarantine.
- The 75 GiB check is a simulated input. No capacity measurement was performed here. A common volume must support 36,000,000,000 bytes plus twice actual source media bytes plus 8.5 GiB. This includes a separate isolated replay copy and the WI058 pack reserve. If the working directory is on another volume, the owner must independently budget it. The 12,000,000,000-byte initial archive ceiling remains in effect.

## Exact private owner interface

Use the independently pinned modules in the WI063 root/no-site supervisor, and keep provider libraries in the separate WI071 worker. No ambient credentials, untrusted import directories or public command entry. Use `/run/atstudio-operations/operations.lock` from the verified B1 config. Require Linux NoNewPrivileges, zero core limits, sufficient resources and exclusive fresh root paths from WI063, WI065 and WI067. Keep the existing source MySQL running. Do not expose data or exceptions to a public log.

`cutover.run(*, approval, cfg, source_uuid, auth, private, helper, ddl, migrations, roster, publish, authority, resume_ok, members, health=None, progress=None)`

| Input | Owner contract |
|---|---|
| approval | The literal B2_TEST_CUTOVER_20261213 after MA checks the applicable approval and all field preconditions |
| cfg, source_uuid | Existing pinned B1 backup configuration and separately verified source UUID |
| auth, private | WI069 field_service.build(config) return values. Pass privately in memory |
| helper, ddl, migrations | WI063 helper JAR bytes, LF-normalized original 43-table DDL bytes and exact five migration filenames mapped to pinned bytes |
| roster | No-argument independently verified issuance and current grants callback under the active fence. Return the WI063 four-tuple |
| members | Independently approved WI069 absolute B1 inventory mapped to uid, gid, mode, sha256, size and type. Exclude the private continuity marker |
| authority, resume_ok | Cheap, bounded, trusted owner checks returning exactly True. The latter must be repeatable under the full B1 fence and independently establish restart safety with no external effects. The authority callback must remain valid throughout startup and recovery |
| health, progress | Default WI069 loopback probes. Optional progress receives a fixed short event string and must not trigger another write |
| publish | Trusted WI071 closure taking keyword roots, db_digest, seal, live_read, fence, replay. Six WI058 path keys are db, ddl, release, authority, media/public and media/private. Seal is the initial PILOT head digest. Return the verified WI066 receipt after the independent witness, replay and OPEN. Never fabricate or derive that receipt from the host alone |

The private controller creates /var/lib/atstudio-b2-cutover/{journal,ddl,db}, the dedicated /opt/atstudio/b2-admission/helper.jar and both WI063 claims and scratch paths. WI069 supplies the verified media copy. WI071 must return a distinct root-protected restore tree with media/public, media/private, authority/exclusions.v1 and db. The controller makes new independent media and ledger copies under /var/lib/atstudio-b2-replay. The result is the owner receipt only after successful application and proxy checks.

## Risks, limits and recovery

Preserve both generations, all private claims and the external witness on any ambiguous result. Do not loop the controller, reissue a cloud write, remove consumed files or infer permission to resume from an offline service. On a proven intact pre-claim failure, resume_b1 attempts an ordered return and the triggering error remains visible. Incomplete service transitions, any enrollment claim or seal and every publication attempt require independent reconciliation. WI067 quarantines failed B2 startup. A process interruption or operator callback error still requires inspecting actual service state. The application does not automatically gain permission from a matching local receipt.

The tests model the DB, service manager, owner, transport and PC, and substitute metadata for POSIX-only calls. They do not establish live cross-process transport, actual signed custody, costs, host readiness, real data migration or opening. No test sent mail or made a payment. WI072 and field verification belong to the MA.

## References

Injected via .claude/config/context-injection-rules.json for sa. Tier 0 core-principles, development-standards, documentation-standards and glossary. Tier 1 security-policy, quality-gates and access-control-policy. Tier 2 AGENTS.md, docs/index.md, React guidance, ADR-20261212-001, REQ003–006 and WI029/032/033/038. WI065–067, WI069 and WI071 interface. Related controls in WI057/058/060/063 and the WI068 review.
