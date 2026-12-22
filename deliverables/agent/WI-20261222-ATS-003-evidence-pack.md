---
version: 1.0
last_updated: 2026-12-22
project: ATS
owner: sa
category: evidence
status: complete
---

# WI-20261222-ATS-003 SENS retirement and NHN Email migration design

## Scope and completion

The [decision record](../user/WI-20261222-ATS-003-summary.md) and this evidence pack are the only outputs of this WI. The sa review on 2026-12-22 KST used the local worktree at 2076274, upstream inventories including untracked sources and the public reference bundle verified by MA. The approval covers design only.

- [x] G1. Mapped emitters to four delivery paths, generated deployment restrictions and historical exceptions.
- [x] G2. Defined an isolated sender contract, durable claims, outcome reconciliation, budget and privacy gates, cutover and fallback. Acceptance cases remain future work.
- [x] G3. Linked both inventories, the [approved scope](../user/REQ-20261222-ATS-001.md) and [sales trial boundary](../user/REQ-20261220-ATS-031.md). Kept runtime, Git, backup and sales actions out of scope.

## Reference documents

The [handoff](WI-20261222-ATS-003-handoff.md) identifies the MA context under `.claude/config/context-injection-rules.json` for sa, architecture and evidence work.

| Tier | Inputs | Purpose |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Project scope, delivery boundaries and terminology |
| 1 | docs/policies/{security-policy,quality-gates,access-control-policy}.md | Credentials, verification and access |
| 2 | docs/index.md, docs/templates/eval-report-template.md | Dated decisions and documentation |
| Context | [B2 scope](../user/REQ-20261213-ATS-006.md), [PC acceptance review](WI-20261220-ATS-139-evidence-pack.md) | Existing volume assumption and bounded test |

## Evidence and trace

| Source | Design decision and negative case |
|---|---|
| [Application inventory](WI-20261222-ATS-001-evidence-pack.md), B2TestRelease 29–36, EmailService 62–158, AuthenticatedBillingRelay 19–57 | Keep authenticated loopback and token semantics. Simulate lost SMTP acknowledgement after acceptance for both signup modes. Prevent accidental invalidation during a stopped relay and preserve neutral recovery responses. |
| Same inventory, BillingMailDispatcher 26–90, CampaignDelivery 38–84, generated policy_046.py 19–40 | Preserve 12 event types and existing recipient checks. Revalidate suppression at claim. Restrict marketing in both generated layers. Keep dormant direct and detailed incident paths closed. |
| [Operations inventory](WI-20261222-ATS-002-evidence-pack.md), [SalesRelay](../../deploy/single-vps/restricted-mail/relay.py#L226), [PC sender](../../scripts/validation/sales_pc/pc_mail.py#L220) | Replace subprocess exit-code success with a bounded typed result. Keep the accepted tuple fast path, address hold on uncertainty, and KST ledger. Add a side table in the same SQLite transaction for attempt binding, then persist result before acknowledgement. Keep the protected PC claim first. Rehearse interrupted writes and stale restore. |
| Same inventory, b2_cutover_host/services.py 248–261, operator_mail.py 16 onward, pc_monitor.py 343–418 and pc_mail.py 174–177, 249 onward | Generate a successor package, matching credentials, route gates and pins. Reject partial generations, new keys in app processes and stale sender settings. Recheck consumption after KST midnight. Test off-VPS alerts independently. Preserve the original schedules and previous baseline. |
| [NHN API](https://docs.nhncloud.com/ko/Notification/Email/ko/api-guide/) | Single recipient, v2.1 authentication vs general endpoint. Fail closed on inconsistent HTTP, header or recipient, malformed frames and missing IDs. Reconcile by request ID or opaque grouping key within bounded dates. Separate provider acceptance, delivery state and observed inbox receipt. |
| [NHN pricing](https://www.nhncloud.com/kr/service/notification/email#pricing), [billing guide](https://docs.nhncloud.com/ko/nhncloud/ko/console-guide/) | Projected KRW 275 inclusive for 500 recipient deliveries at 0.5 plus 10% VAT. Require separately approved allocation for each route before sending. Disregard contingent discounts when reserving capacity. |
| [NHN Email console](https://docs.nhncloud.com/ko/Notification/Email/ko/console-guide/), [service policy](https://docs.nhncloud.com/ko/Notification/Email/ko/service-policy/), [SENS notice](https://support.ncloud.com/notice/2365) | Validate sender domain and processing notice before disclosure. Preserve minimum suppression and delivery proofs before retirement. Keep the new and legacy verification records compatible during the rollback window. |

## Reproduction and checks

Run from the project root in PowerShell. The upstream packs list discovery expressions, counts, exclusions and indirect call sites.

~~~powershell
git rev-parse --short HEAD
Get-Content -Encoding utf8 deliverables/user/WI-20261222-ATS-00[12]-summary.md
Get-Content -Encoding utf8 deliverables/agent/WI-20261222-ATS-00[12]-evidence-pack.md
Get-Content -Encoding utf8 deploy/single-vps/restricted-mail/relay.py | Select-Object -Skip 179 -First 93
Get-Content -Encoding utf8 scripts/validation/sales_pc/pc_mail.py | Select-Object -Skip 180 -First 92
~~~

Static review confirmed the separate durable relay claim and the pinned sales worker with discarded standard output. No tests, provider calls, credential access, billable operations, service inspection, Git writes or live changes were performed under this WI. All runtime cases in the decision record are future acceptance criteria.

## Risks and rollback

This documentation has no runtime rollback. A future switch must fence the prior sender before enabling the successor. Never replay uncertain attempts or reset consumed allowances. Preserve protected ledgers across rollback and restore. If current state, eligibility, provider authority or delivery proof cannot be established, keep dispatch held and signal locally. Separate nightly backup success from alert delivery. Actual timer state remains unverified.

## Follow-up

This WI blocks no successor under the approved REQ. Future implementation requires a separate scope covering local sender and ledger work, mock failures, package verification, independent review, then explicit external gates for provider enrollment, privacy publication, spend, DNS, scoped trial and rollout.
