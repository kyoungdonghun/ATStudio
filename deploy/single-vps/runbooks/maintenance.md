# Operator handover and incident response

**2026-12-23 KST · Decision guide only.** Start with [current operations](../../../docs/current-operations.md).
Keep B2 within the existing pilot. Keep the sales candidate isolated, commercial
sales and LIVE closed. This guide grants no access or change authority.

## Take over an incident

1. Record one restricted reference, environment, first symptom and time, affected function, last known good evidence, open attempts, responsible person and next review time. Pass only the reference and impact to support. Omit addresses, links, keys, raw logs and provider bodies.
2. Compare approved release and effective configuration with dated evidence for that environment. Verify the named operator's access scope and expiry. If access fails, refer to the access owner. Never borrow credentials, broaden permissions or fall back to a legacy account.
3. Prioritize suspected exposure, duplicate charges or data loss immediately with the service owner and relevant privacy, finance or recovery lead. For availability or delivery incidents, record the affected period and escalate before the agreed deadline. If the primary is unavailable or alerts are silent, use the approved independent channel to the alternate. If contacts or deadlines are missing, flag the gap to the client owner immediately and keep changes on hold. Record actual human acknowledgement separately.

## Decide what stays on hold

| Signal | Evidence to compare under approved read access | Decision |
| --- | --- | --- |
| Playback failure or unexpected file access | Check release, proxy and application decisions, role, recording version and separate stream availability. | Keep first and repeat original downloads blocked, including direct paths and HEAD. Never substitute the original for a missing stream. Escalate suspected exposure without fetching the file. |
| Service degradation or cost warning | Compare reachability, TLS expiry, error rate, latency, queue age, space, transfer and billing period with agreed limits. Separate measured traffic, projected charges and actual invoices. | Hold rollout or capacity increases. Escalate forecast overruns before spending. Record any missing threshold. |
| Missing backup or alert | The [one-off B2 checkpoint](sales-readiness.md#current-b2-checkpoint) scheduled server capture for December 23 at 23:00 KST. Keep the PC signed in, awake and online 22:51–23:50. Compare the signed receipt and stored inventory after 23:40, allowing the 23:45 final poll. | Fault-only silence proves nothing. At cutoff preserve missing or conflicting evidence as unresolved, including consumed claims. Keep December 19 as the last verified point pending new proof. No replay, new date or deletion. Retain the 12 GB cap and January 22, 2027 review. |
| Order, callback or payment notice missing | Finance checks the order first. Match owner, amount, currency, period, provider approval, cancellation, refund, settlement and entitlement with the local ledger before checking the notice claim. | A missing message cannot undo a charge. Hold disputed effects and preserve late callbacks. Never repeat payment, refund, grant rights or reactivate a subscription from a timeout or mail result. |

## Resolve mail uncertainty

NHN Cloud Email is the selected SENS replacement. [Offline review](../../../deliverables/user/WI-20261222-ATS-024-summary.md)
does not establish enrollment or delivery. Track member mail, VPS alerts, PC
alerts and sales TEST separately. The [Windows bridge](../../../scripts/nhn_mail/README.md#windows-launcher)
requires a trusted direct JDK 17 bin/java.exe, with matching javac.exe for the
fixture. Reject javapath wrappers. Keep live activation and SENS fallback off.

1. Preserve the original claim even on timeout. Compare the attempt, grouping key, request time, sender and recipient binding, request ID and sequence where available against a single authorized provider record. Missing, ambiguous or conflicting results stay unresolved. Separate submission, provider processing, inbox receipt and link validity. No automatic resend or reactivation.
2. For signup, compare committed account and token validity privately. In the [Windows synthetic delay case](../../../deliverables/user/WI-20261223-ATS-049-summary.md), the worker accepted the message. A 48-second SMTP delay caused the application to return 503 with no new account or token. The application rejected the link with 403. Never disclose account existence or forward a token. Guide a fresh signup only after reconciliation rules out both an existing account and a usable token. The one-off sales TEST also requires fresh approval and a new reservation.
3. For a payment notice marked `UNKNOWN`, follow the finance check above. The same exercise retained one approved mock payment and an active subscription through each notice failure.

## Return and hand over

The recovery custodian and independent reviewer follow [recovery and return gates](sales-readiness.md#trial-closure-and-return-decisions).
Check later exclusions including [track 221 and its files](../../../docs/registry/git-checkpoint-20261223.md#december-19-cleanup).
Keep conflicting copies isolated. The [ordinary application unit](../systemd/atstudio.service)
specifies `Restart=on-failure`. Check effective supervision and keep writers
fenced across restarts. Require independent approval before starting a restored
copy. Before any switchback or reopening, reconcile transactions, confirm one
writer, verify access denials and service health, and obtain explicit return
approval. Preserve the failure, decisions, reviewer, residual risk and next owner.

Before new sales, the client must assign the [operating roles and targets](sales-readiness.md#future-operating-agreement),
approve support hours, escalation contacts, access revocation and key custody,
and settle the [open sales decisions](../../../docs/current-operations.md#sales-and-maintenance).
The operator owns shift checks and change records. Finance owns transaction
reconciliation. The client decides rights, channel duties, consent, notices,
retention and launch. Require separate TEST approval, independent seven-day
monitoring with human response, separate-host recovery and rollback evidence.
Pilot coverage and local drills do not establish those commitments.
