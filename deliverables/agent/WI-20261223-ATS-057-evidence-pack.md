# Evidence Pack · WI-20261223-ATS-057

## Summary and scope

December 23, 2026 KST · sa · Windows · shared working tree on main at `bf35a9a66899a2ac6bb9c134e3c814c7697a4565`. The ordinary UI-to-H2 record covers 22 operations across separate local runs. The remaining 15 have release conditions only.

- [x] Reconcile unique inventory numbers, actors, entry points, effects and prerequisites.
- [x] Check the final results of WI054–056 independently against local reports and retain the failed attempts.
- [x] Close the local scope only. No successor in the [handoff](WI-20261223-ATS-057-handoff.md).

## Reference documents

Injected via the handoff under `.claude/config/context-injection-rules.json`, sa, tiers 0 and 1, local release scope review.

| Tier | References and purpose |
| --- | --- |
| 0 | `docs/standards/` core-principles, documentation-standards, development-standards and glossary for traceability and terminology |
| 1 | `docs/policies/` security-policy and quality-gates, `docs/architecture/system-design.md` for access and evidence boundaries |
| 2 | [Decision entry](../../docs/index.md#current-decision-entry), [operations](../../docs/current-operations.md#sales-and-maintenance), [roadmap](../user/REQ-20261220-ATS-031.md), [prior ten](../user/REQ-20261223-ATS-007.md), [sales readiness](../../deploy/single-vps/runbooks/sales-readiness.md), frontend standards and React guidance from the handoff |
| 2 | [Inventory](../../scripts/validation/sales_held_operations.psv), [WI043 source matrix](WI-20261223-ATS-043-evidence-pack.md#ordinary-source-matrix), [prior recommendations](../user/WI-20261223-ATS-043-summary.md), [WI048](../user/WI-20261223-ATS-048-summary.md), [WI050](../user/WI-20261223-ATS-050-summary.md) and the three reviews below |

## Evidence pointers and changes

- [REQ008](../user/REQ-20261223-ATS-008.md) records the user's three decisions and closes only this review. [Summary](../user/WI-20261223-ATS-057-summary.md) gives the operator, effects, alternatives and release conditions. Only row ⑭ of [current operations](../../docs/current-operations.md#L62) changed. This pack supplies the audit trail. Prior evidence remains intact.
- The inventory row number is its one-based position after the header. Earlier UI evidence covers 4, 5, 21, 23, 25, 28–31, 35–37. The reviewed set covers 6–9, 13, 14, 16–19. The latter repeats WI051–053. No run combines the 22 on one build.

| Remaining rows | Source check and operating boundary |
| --- | --- |
| 2 | [FAQ](../../frontend/src/pages/public/SubscriptionPlanPage.tsx#L84), [runbook](../../docs/design/payment-operations-runbook.md#L75) and [member service](../../src/main/java/com/atstudio/atstudio/service/UserSubscriptionService.java#L135) support immediate upgrades and scheduled changes. Verify both paths and the zero-difference case before sale. |
| 10–12 | [General correction](../../src/main/java/com/atstudio/atstudio/service/AdminSubscriptionCorrectionService.java#L191) locks the admin at 215, 267 and 309. Check execution against changed state and unresolved orders. The [dialog](../../frontend/src/pages/admin/UserSubscriptionCorrectionModal.tsx#L823) also denies outgoing mail at 1051 and 1185. The [success branch](../../src/main/java/com/atstudio/atstudio/service/AdminSubscriptionCorrectionService.java#L327) emits a billing event when enabled. Align the UI and prove configured behavior before sale. Event publication alone cannot establish delivery. |
| 24 | [Campaigns UI](../../frontend/src/pages/admin/MailCampaignsPage.tsx#L397) and [service](../../src/main/java/com/atstudio/atstudio/service/campaign/CampaignService.java#L91) share a publish operation across policy and marketing. The current B2 filter does not establish a sales restriction. Require a sales server and UI restriction to TERMS, ADVERSE_TERMS and PRIVACY for 23–24, including preexisting drafts. Verify the notice, due cohort and transport separately. |
| 32–33 | [Create](../../src/main/java/com/atstudio/atstudio/service/TrackService.java#L88) and [retry](../../src/main/java/com/atstudio/atstudio/service/TrackService.java#L490) support catalog administration. Keep selection restrictions, generation checks and readiness gating. Verify files, stream and stale retry behavior. |
| 3, 20, 26, 22 | Use WI043's role and service bindings. Price increases require prior announcement and renewal choice tests. Couple social callback to profile completion and the existing age and consent decisions. Preserve [withdrawal](../../src/main/java/com/atstudio/atstudio/service/campaign/MarketingPreferenceService.java#L56) for earlier recipients if any. Check exclusion with 21 before advertising. |
| 1, 15, 27 | Keep [billing key cleanup](../../src/main/java/com/atstudio/atstudio/service/BillingAgreementApplicationService.java#L385) distinct from stopping renewal. Leave settlement exceptions open pending review. The role-only UI understates [administrator update scope](../../src/main/java/com/atstudio/atstudio/service/UserService.java#L398). |
| 34 | [DELETE](../../src/main/java/com/atstudio/atstudio/service/TrackService.java#L416) severs four associations. The alternative [admin PUT](../../src/main/java/com/atstudio/atstudio/controller/TrackController.java#L194) is outside the inventory. The [editor](../../frontend/src/pages/creator/TrackEditPage.tsx#L258) always requests tag replacement. Verify a deactivation-only submission with no replacement or files through both [update branches](../../src/main/java/com/atstudio/atstudio/service/TrackService.java#L341). Check pending audio cancellation, likes, playlist, album and tag links, issued licenses and download history before and after. No permission expansion. |

## Commands and results

Ran read-only `git branch --show-current`, `git rev-parse HEAD`, `git status --short`, scoped source searches and `python -B scripts/validation/sales_held_workflows.py`. The latter matched 171 relay entries, 132 pricing entries, 37 holds, two separate exclusions, 12 PC routes, 36 UI call sites, one standalone operation and 37 service markers. Static checks do not prove a live request.

For the scope check, read the PSV with Python `csv.DictReader` and delimiter `|`. The initial inline checker also parsed the three JUnit counts as operation numbers and stopped on the assertion. Limiting extraction to the first two summary sections verified the following groups. The five groups including the prior 12 and reviewed 10 contain every number 1–37 exactly once. The PSV contained 37 distinct operations. All 78 local Markdown links resolved across the four documents, including heading and line checks. `git diff --check -- docs/current-operations.md` passed with one row replaced.

| Classification | Exact set |
| --- | --- |
| Before first sale | 2, 10, 11, 12, 24, 32, 33 |
| Conditional | 3, 20, 22, 26 |
| Hold | 1, 15, 27, 34 |

## Tests and limits

WI057 read existing local outputs without running application or test tasks. For each directory below, parse `build/<directory>/test-results/test/TEST-*.xml` with Python ElementTree. Sum tests, failures, errors and skipped across suite roots. Count lines starting with `DATABASE ` in system-out. Final reports showed zero failures, errors or skips.

| Evidence owner | Ordinary directory | JUnit executions | DB checks | Failures retained in the linked history |
| --- | --- | ---: | ---: | --- |
| [WI054 cr](WI-20261223-ATS-054-evidence-pack.md) | wi054-ordinary | 64 | 32 | Five pre-fix failures and two stopped compilations. Exclude intermediate 55 and 59. |
| [WI055 qa-integ](WI-20261223-ATS-055-evidence-pack.md) | wi055 | 103 | 11 | Two initial failures, corrected alias expectation, two intermediate fixture failures and a stale frontend fixture. |
| [WI056 re](WI-20261223-ATS-056-evidence-pack.md) | wi056 | 39 | 19 | One original response mismatch, compilation stop, preflight stop and stale source anchors. |

The three ordinary sets have disjoint test classes and total 206 executions and 62 DB checks. WI056 includes repeated display names. Keep the 148 frontend passes in `build/wi055/frontend-final.log` separate. Candidate `wi054-sales` passed 40. Release source configuration `wi056/sales-tests` passed 280 before the last correction edits. Only three affected classes ran again in `wi056/sales-final` with 74 passes, including one added case. Do not add overlapping runs.

WI054's confirmed-invalid outcome covers inactive plan, member-type mismatch and elapsed applicable expiry. The browser exercised an inactive plan through approval of a replacement, with no replacement execution. The paid-period tests used synthetic order evidence and repository doubles. Preserve uncertain outcomes, authorization and transient failures without forced closure or monetary replay. No general correction approval policy or two-person rule follows from those tests.

## Risks and rollback

All 37 remain held in both sales trials. No operational checks, external transactions, delivery, real registration, production database or sales deployment were performed. To withdraw this review, remove only these two WI057 reports, restore the prior ⑭ row and revert only the REQ008 status and appended decision and completion sections. Preserve all source changes and earlier records. No runtime rollback applies.
