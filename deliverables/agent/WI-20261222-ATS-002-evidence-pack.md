---
version: 1.0
last_updated: 2026-12-22
project: ATS
owner: sa
category: evidence
status: complete
---

# Evidence Pack WI-20261222-ATS-002

## Summary

Four operational or candidate delivery paths depend on SENS outside the application source, including two PC paths that can bypass the VPS.

## Scope / DoD check

The sa review used public working-tree source on 2026-12-22 KST, branch main at `207627434fa350a8908f9d4eb02d1115a9ce9496` plus local changes. See [handoff](WI-20261222-ATS-002-handoff.md), [request](../user/REQ-20261222-ATS-001.md) and [summary](../user/WI-20261222-ATS-002-summary.md).

- [x] G1 maps dispatch, packaging, indirect controls and historical evidence. WI001 owns application and UI coverage.
- [x] G2 identifies constraints for provider substitution and reconciliation. WI003 owns the final API contract and pricing cross-check.
- [x] G3 limits the patch to these two documents and preserves existing deployment, claims, backup and TEST boundaries.

## Reference documents

| Injection | Pointers |
|---|---|
| Tier 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` |
| Tier 1 | `docs/policies/{security-policy,quality-gates,access-control-policy}.md` |
| Tier 2 | `docs/index.md`, `docs/templates/eval-report-template.md` |
| Rule | `.claude/config/context-injection-rules.json`, sa architecture review, required tier 0 |
| Acceptance scope | [B2 deployment record and ceilings](../user/REQ-20261213-ATS-006.md#L52), [sales trial](../user/REQ-20261220-ATS-031.md), [prior evidence](WI-20261220-ATS-139-evidence-pack.md) |

## Evidence pointers and disposition

The B2 cutover is recorded in [REQ006](../user/REQ-20261213-ATS-006.md#L23). Package sources establish behavior for those versions. A later approved inspection must match deployed units, effective flags and artifact identities before switching any route.

| Owner and path | Evidence and implementation requirement |
|---|---|
| B2 application relay | [Runtime](../../scripts/deployment/b2_release_check/runtime.py#L128) routes authenticated SMTP to loopback 19125. [Policy 046](../../scripts/deployment/b2_release_check/policy_046.py#L19) and [release transformations](../../scripts/deployment/b2_release_check/release_046.py#L127) override base defaults, enable campaign dispatch and deny marketing kind 25 in both generated layers. Keep reserved test domains blocked, 500 per month, 15 per recipient per day and 5 seconds between the same kind. [Generated mail tests](../../scripts/deployment/b2_release_check/test_mail_046.py#L128) cover kinds 1, 3 and 10–24 including payment 17, inquiry 21 and operator 22. Keep trial stage 2 separate. |
| Delivery worker | [Relay](../../deploy/single-vps/restricted-mail/relay.py#L28), lines 28–133, 188–264 and 379–414, validates one recipient, sender, subject, template, body and allowed URLs before submission. Preserve the existing MIME size, field sizes, operator pin and recipient checks. [SalesMailSubmit](../../scripts/validation/feature-trial/SalesMailSubmit.java#L26) and [SensTrialSubmit](../../scripts/validation/feature-trial/SensTrialSubmit.java#L51) load the transport from the worker JAR. The current subprocess contract loses the provider request ID. Replace the interface with a typed single-recipient outcome linked to a durable attempt before acknowledgement. |
| VPS operator relay | [Operator service](../../deploy/single-vps/operator-mail/operator_mail.py#L16) listens independently on loopback 19437. Keep kind 22 and probe 26 only, pinned operator, 30 per month, 4 per day and 60 seconds between like notices. [Bundle](../../deploy/single-vps/operator-mail/operator.py#L19), [submitter](../../deploy/single-vps/operator-mail/OperationalMailSubmit.java#L14) and [control](../../deploy/single-vps/operator-mail/control.sh#L67) embed the legacy worker and a one-event probe. Version the package separately. No replay of old probes. |
| Deployment and keys | [Restricted service](../../deploy/single-vps/restricted-mail/atstudio-restricted-mail.service#L13) and [operator service](../../deploy/single-vps/operator-mail/atstudio-operator-mail.service#L12) reference the same encrypted provider source with separate local authentication and ledgers. [Enrollment](../../deploy/single-vps/restricted-mail/enroll.py#L50) expects a service ID and a signed-request key pair. Use distinct versioned encrypted NHN configuration by purpose with project, sender and route checks. Confirm actual project separation before relying on independent quotas. Keep old material untouched during review. |
| B2 package verification | [Assembly](../../scripts/deployment/b2_release_check/assemble.py#L147), [credential mapping](../../scripts/deployment/b2_release_check/mail-vault.conf#L5) and [launch](../../scripts/deployment/b2_release_check/launch_052.py#L130) bind sender and artifacts. In [cutover](../../scripts/deployment/b2_cutover_host/) trace services_render.py lines 15–17, 91–102 and 145, field_receiver.py 54–56, services.py 184 and 248–261, stage_archive.py 287. The archive, accepted file set, worker classes, JAR identity and routing checks must move together. Build a new verified version and restart rehearsal without replaying the B1 migration or weakening old pins. |
| PC backup monitoring | [B2 PC monitor](../../scripts/deployment/b2_evening_live/pc_monitor.py#L24), lines 24–31 and 343–418, is date-bound to Dec 13–19. Its 23:35 check writes a daily protected claim before sending and a separate acceptance record only after acknowledgement. [Installer](../../scripts/deployment/b2_evening_live/pc_install.ps1#L14) and ALERT_PINS bind monitor, relay, alert delivery, transfer and protocol files. [Monitor bootstrap](../../scripts/validation/backup-admin-monitor/monitor.py#L115) and [operational helper](../../scripts/validation/feature-trial/operational_mail_trial.py) lead to a local protected credential and Java worker for kind 22. Keep direct PC egress independent of VPS health, daily claims and signed receipts. Version the new worker and pins without touching the backup schedule. The [Dec 20 check](../user/WI-20261220-ATS-049-summary.md#L9) found no subsequent timer. No current timer is inferred. |
| Sales ⑮ PC acceptance | [PC mail](../../scripts/validation/sales_pc/pc_mail.py#L25), lines 25–49, 58–132, 174–177 and 184–266, [operator](../../scripts/validation/sales_pc/pc_operator.py#L62), lines 36, 62–73 and 254–308, [review list](../../scripts/validation/sales_pc/reviewed.sha256) and [tests](../../scripts/validation/sales_pc/test_pc_mail.py#L115) bind the local provider, sender, claims and December 2026 free usage threshold of 998 out of 1,000. Remove the free-message assumption in checks and prompts. Recheck KST rollover and consumption across releases. Keep one designated adult, one KRW 9,900 monthly TEST approval and two single deliveries to the approved inbox. Keep original files, LIVE and recurring charges disabled. No external trial authorized by this review. |
| Privacy and budget | [Policy generator](../../scripts/deployment/b2_policy/prepare.py#L153) and [test](../../scripts/deployment/b2_policy/test_prepare.py#L106) name the old vendor. Publish a new reviewed version with matching document hashes and preserve earlier acceptance evidence. The B2 quantity cap and prior cost ceiling are separate. WI003 must evaluate new unit pricing, VAT, test and operator traffic, account-wide consumption and approval before any new send. |

## Recovery and historical boundaries

- The legacy [backup alert dispatcher](../../scripts/deployment/backup/alert_delivery.py#L98) offers `smtp-tls` and `sens-relay`. The latter requires loopback 19125. It does not select the operator relay on 19437. The independent Windows path uses a local worker directly. Importing a shared helper does not establish that either VPS listener received a PC alert.

- Preserve [relay](../../deploy/single-vps/restricted-mail/relay.py#L188) SQLite transaction claims, hashes derived from links or billing events, recipient and kind limits, and KST counters across the switch. Deduplicate globally across versions within each logical route. Accepted replays stay acknowledged. In-flight and uncertain attempts stay held. Retain protected provider, attempt, request and recipient-result identifiers for reconciliation without message bodies, raw recipients or authentication links. Provider acceptance alone cannot establish delivery.
- [B2 data guard](../../scripts/deployment/b2_data_transition/guard.py#L18), [initial payload](../../scripts/deployment/b2_initial/payload_058.py#L19), [sales projection](../../scripts/sales_migration/project.py#L16) and [database scripts](../../scripts/database/) for billing mail, campaigns and operational mail cover SQL state. They do not demonstrate recovery of standalone relay ledgers or PC claims. Require a separate protected reconciliation baseline before reopening dispatch after restore. Block external mail in restore drills and extend the [negative configuration check](../../scripts/deployment/backup/full_restore_prep/test_prepare.py#L70) to both providers. The [storage mailbox](../../scripts/deployment/b2_release_check/storage_056.py.in#L53) is a file exchange, outside mail transport scope.
- Retain [earlier delivery modes](../../scripts/deployment/backup/alert_delivery.py#L87), [daily launcher](../../scripts/deployment/backup/daily_windows.py#L157) and [packaging](../../scripts/deployment/backup/b2_evening_pc/prepare.py#L17) as source history and compatibility inputs for the PC monitor. Preserve legacy status values. The [readiness note](../../scripts/deployment/backup/READINESS.md#L47) covers a separate storage choice. Keep [retained reconstruction](../../scripts/reconstruction/retained-20261026/), historical runbooks, [mail trial](../../deploy/single-vps/mail-trial/), [receipt trial · public summary](../../scripts/validation/offline-rehearsals.md#scope-of-reconstruction) and one-off [trial commands](../../scripts/validation/feature-trial/) immutable. Exclude legacy senders from successor packages. Port only callers still used by the four paths.

## Commands and outputs

Local read-only inventory used `git ls-files -co --exclude-standard -- scripts deploy` and `git ls-files -- scripts deploy`. Of 769 paths, 116 were untracked. Compare path sets from `rg -l --hidden '<expression>' scripts deploy` using the following expressions.

~~~text
(?i)(?:\bsens\b|sens(?:trial|domain|mail|_accepted|_alert)|ncp[_:-]mail|ncpmailtransport|salesmailsubmit|네이버\s*클라우드|naver\s*cloud|ntruss\.com)
(?i)19125|19437|atstudio-.*mail|mail-relay|restricted-mail|operationalmailsubmit|DomainTrialSend|backup-admin-monitor|daily_windows|mail\.transport|smtp|sales\.sqlite|provider\.json|sender_sha256|mail\.zip|mail_sha|billing_mail_notices|mail_campaign|mail-vault|mail_budget|alert_delivery|pc_monitor\.py|pc_mail\.py
(?i)\bsens\b|\bncp\b|SENS_|NCP_|ntruss|ncloud|naver\s*cloud|네이버\s*클라우드|ncpmail|sensmail|sensdomain|senstrial
~~~

The first expression matched 42 paths including 9 untracked. The second added 124 context paths. The third added 7 further paths including a negative test and archival records. The union contains 173 paths including 29 untracked. These are search hits, not a change count. Ignored files, private installations and secrets are excluded.

## Tests, risks and rollback

No application, service, API or test suite ran. Only this evidence pack and the linked summary were added. There is no runtime rollback for this review.

For implementation, rehearse generated artifact verification, single delivery, simultaneous workers, uncertain timeouts, duplicate callbacks, restart, PC dispatch during VPS outage, quota rollover and restore with blocked egress. Stop intake and drain old workers before switching. Route new work to one provider at a time. Revert only with compatible ledgers and a still-authorized healthy sender. Otherwise hold new messages, reconcile uncertain attempts and alert locally without relying on the affected provider.

## Follow-up

WI-20261222-ATS-003 combines this inventory and WI001 with official provider specifications. No change to access, original-download restrictions, scheduled backups, DNS, paid usage or real mail follows automatically.
