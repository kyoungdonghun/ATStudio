---
version: 1.0
last_updated: 2026-12-23
project: ATS
owner: MA-DOCOPS
category: guide
status: active
dependencies:
  - path: registry/git-checkpoint-20261223.md
    reason: Operational evidence and historical references
  - path: ../deliverables/user/REQ-20261220-ATS-031.md
    reason: Original sales sequence
  - path: ../deliverables/user/WI-20261223-ATS-032-summary.md
    reason: Reviewed sales rehearsal and remaining decisions
---

# AT.M operations and release decisions

**2026-12-23 KST · Keep the B2 pilot in its existing scope.** Playback remains
available under the pilot rules. First and repeat original-file downloads,
commercial sales and Toss LIVE remain closed. The [December restrictions](registry/git-checkpoint-20261223.md#december-13-b2-restrictions)
supersede November B1 download acceptance. The [sales preview](../src/salesCandidate/java/com/atstudio/atstudio/config/SalesCandidate.java)
runs separately. This page summarizes dated records without a new service check.

Use the [operator handover and incident guide](../deploy/single-vps/runbooks/maintenance.md)
for shift checks, escalation, uncertain orders and mail, and return decisions.

## Backup and recovery

| Evidence owner and time on December 23 | What the evidence establishes |
| --- | --- |
| [Operator, 15:14–15:18](../deliverables/user/WI-20261223-ATS-016-summary.md) | PC reports, VPS receipts and storage agreed on 28 objects for December 13–15 and 19. December 16–18 failed. December 20–22 had no receipts. December 19 remains the last verified set in these records. |
| [MA, 16:50–16:56](../deliverables/agent/WI-20261223-ATS-023-evidence-pack.md) | The later VPS and Windows check supersedes the earlier empty schedule. Only **December 23 at 23:00** was scheduled. The server captures and the PC signs and polls. **Outcome unresolved.** No later dates or full restore are established. |

For [that one reservation](../deliverables/user/WI-20261223-ATS-023-summary.md),
the PC window was 22:51–23:50, signed receipt and inventory comparison after
23:40, final poll at 23:45. Preserve unresolved claims without replay. The
12 GB cap and January 22, 2027 retention review remain. No automatic deletion.

**Restore check.** [Test track 221 and two files](registry/git-checkpoint-20261223.md#december-19-cleanup)
were removed on December 19. Check older recovery points for reappearance
before reopening. The earlier cleanup grants no authority to delete again.

## Mail decision

[NHN Cloud Email](../deliverables/user/REQ-20261222-ATS-001.md) is the selected
replacement for SENS. The [December 22 review](../deliverables/user/WI-20261222-ATS-024-summary.md)
tested offline packages. Enrollment, external delivery and operational cutover
remain unverified. Check [member mail, VPS alerts, PC alerts and the sales trial](../deliverables/user/WI-20261222-ATS-002-summary.md)
separately. Legacy SENS code and past inbox results do not verify NHN.
Recheck usage and cost with the selected provider before any external TEST.

## Sales and maintenance

The [original roadmap](../deliverables/user/REQ-20261220-ATS-031.md) governs the
numbers below. Earlier local tasks ⑮–⑲ were parts of ⑭. The [December 23 Windows review](../deliverables/user/WI-20261223-ATS-032-summary.md)
and [follow-up review](../deliverables/user/WI-20261223-ATS-050-summary.md) used synthetic data.
**⑭–⑰ remain open.** The final two stages require separate decisions.

| Stage | Evidence and remaining work |
| --- | --- |
| ⑭ Sales functions | [Scope audit](../deliverables/user/WI-20261223-ATS-069-summary.md) · Both limited sales trials intentionally exclude 37 existing operations. The first external TEST does not require opening them. In ordinary mode, **29 of 37** reached H2 through Chrome across the [first 12](../deliverables/user/WI-20261223-ATS-048-summary.md), [10 independently reviewed workflows](../deliverables/user/REQ-20261223-ATS-008.md) and [seven first-sale workflows](../deliverables/user/WI-20261223-ATS-061-summary.md). The [local independent review](../deliverables/user/WI-20261223-ATS-065-summary.md) covered the seven and a separate status-only track update. Sales repairs may restore only the verified paid plan, cycle and expiry. Refunds follow a separate process. Deactivation preserves links and history but cancels a pending replacement. [Integrated sales recovery](../deliverables/user/WI-20261223-ATS-066-summary.md) was [checked on staged cancellation data](../deliverables/user/WI-20261223-ATS-067-summary.md) with [simulated browser responses](../deliverables/user/WI-20261223-ATS-068-summary.md). This trial blocks replacement uploads. Recovery needs a separate activation request, the retained snapshot, no outstanding worker and matching files, registration and license history. A restart while cancelled loses the snapshot and leaves the track inactive. [Four conditional operations and four holds](../deliverables/user/WI-20261223-ATS-057-summary.md) remain. The [19+ sales declaration](../deliverables/user/WI-20261223-ATS-006-summary.md) verifies neither age nor guardian consent. Keep minors out of sales signup and purchases pending client decisions on proof, consent, rights and channel duties. |
| ⑮ Integration | The [first external TEST](../deliverables/user/WI-20261223-ATS-018-summary.md) still requires a designated adult, verified build, sender, TEST merchant and zero extra cost. The proposed limit is one individual STANDARD monthly KRW 9,900 TEST order, one issuance, one approval and two messages to one inbox. Preserve uncertain outcomes without retry or cleanup. |
| ⑯ Recovery and monitoring | The [later local rehearsal](../deliverables/agent/WI-20261223-ATS-030-evidence-pack.md) started a second MySQL-backed copy on the same PC. Separate-host recovery with real keys, seven real days of independent monitoring and human response, representative mixed load and rollback against agreed targets remain open. |
| ⑰ Pilot closure and migration | [Rehearsals](../deploy/single-vps/runbooks/sales-readiness.md) used fixtures. Obtain client approval for notice, closure, refunds, retention and erasure. Reconcile external transactions, rights and files before transfer. |
| ⑱ Toss LIVE | Held. [Merchant onboarding and limited acceptance](../deliverables/user/WI-20261219-ATS-020-summary.md) require client participation and explicit approval. Prove recovery and reconcile charges, renewals, cancellations, refunds, settlements, entitlements and notices. |
| ⑲ Opening and maintenance | Proposed after acceptance and a release decision. Confirm promised delivery, [assign incident and recovery owners](../deploy/single-vps/runbooks/sales-readiness.md#future-operating-agreement), and hand over monitoring, rollback, escalation and cost reviews. |

## Maintaining this record

Update only the affected decision when newer approved evidence arrives. Link
the dated REQ and WI, record the owner, environment and limits, and preserve
the original result. Verify build identity and effective configuration before
acting. See [evidence reading order](index.md#evidence-reading-order) and
[source and historical references](registry/git-checkpoint-20261223.md).
