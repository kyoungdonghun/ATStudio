# WI-20261220-ATS-027 · Integrated sales release contract

## Summary

On 2026-12-20 KST, qa-integ reconciled three designs on Windows, main 2076274 with uncommitted inputs. Proceed to local implementation only. Paid activation remains on hold.

## Scope and DoD

- [x] Compare the [application](WI-20261220-ATS-024-evidence-pack.md), [web and proxy](WI-20261220-ATS-025-evidence-pack.md) and [migration](WI-20261220-ATS-026-evidence-pack.md) contracts.
- [x] Specify ordering, refusal behavior, recovery and future acceptance evidence.
- [x] Deliver this document and the [Korean handoff](../user/WI-20261220-ATS-027-summary.md). No code or configuration changed.

## Reference documents

[REQ](../user/REQ-20261220-ATS-009.md) · [handoff](WI-20261220-ATS-027-handoff.md) · [decision baseline](WI-20261220-ATS-023-evidence-pack.md). Injection guidance in .claude/config/context-injection-rules.json assigns tiers 0 and 1 to qa-integ.

| Tier | Injected references | Purpose |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md | Scope and contracts |
| 1 | docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md | Acceptance and release controls |
| 2 | docs/templates/{eval-report-template,requirements-request-template,wi-subagent-handoff-template}.md, .agents/skills/react-best-practices/AGENTS.md, docs/index.md | Review and navigation |

## Evidence pointers and precedence

Use WI024 for server eligibility and job authority, WI025 for routes and presentation, WI026 for transfer and durable receipts. This section resolves their intersections. A denial in any applicable layer wins. No public capability grants a right.

1. First local slice: add the distinct sales-release build and initializer beside [Gradle's guarded variant](../../build.gradle#L157). Keep the four build modes mutually exclusive. Enforce the six domain bindings, two controllers and [strict payment response branch](../../src/main/java/com/atstudio/atstudio/service/payment/provider/recurring/TossBillingProvider.java#L693). Pair it with a separate [Vite mode](../../frontend/vite.config.ts#L123) and a reviewed sales proxy template. Generate releaseId before compilation. Bind outputs, schema, policy and route inventory by digest outside the bundle. Validate rendered origins and upstreams independently per environment. Promote the same tested JAR and web bytes. Changing them requires renewed acceptance.
2. Extend [public capabilities](../../src/main/java/com/atstudio/atstudio/dto/util/PublicCapabilitiesResponse.java#L7) inside the existing payload. Example for an admitted isolated participant, with enrollment allowed but checkout and originals still off:

```json
{
  "sales": {
    "contractVersion": 1,
    "releaseId": "example-build-01",
    "environment": "TEST",
    "phase": "RESTRICTED",
    "signupEnabled": true,
    "checkoutEnabled": false,
    "downloadsEnabled": false
  }
}
```

3. HOLD has no public business routes or jobs. Use an independent maintenance page without requiring public bootstrap. Run migration, backup and read-only checks under separate authority. Use a disconnected restored copy or admitted RESTRICTED session for interactive proof. Keep external delivery and billing disabled during restore. Reject TEST OPEN. Enforce origin, audience, version and state at request time and again before dispatch. A missing or stale sales contract blocks sensitive actions. While OPEN, checkout off also stops new renewals and upgrade charges. Retain owner remedies and controlled reconciliation.
4. Resolve catalog gaps before irreversible closure. Preserve existing listening links. Refuse unsupported product coverage and original requests. Hold all affected checkout when coverage cannot be isolated. Never synthesize ISRC or change issued recording generations. A missing required mapping prevents acceptance of that sale inventory. Do not substitute a preview DB or weaken its startup rule.
5. Create the target offline before normal startup. The 62 application tables exclude the separate atomic initialization receipt. Protect the receipt in the same consistent backup and compare it with independent evidence. Source closure, launch, and each deployment have distinct identities. Bind the original launch receipt to its historical release, then validate authorized lineage for later compatible releases. Keep both counts and paid records intact across subsequent restores. Never treat an empty database as transfer proof.

6. [B2](../../src/main/java/com/atstudio/atstudio/config/B2TestRelease.java#L25) disallows listening and pilot mode. [Track listing](../../src/main/java/com/atstudio/atstudio/service/TrackService.java#L186) applies selected IDs only in listening mode. Preserve activation in both B2 and sales. Compare actual pre-transfer visibility and evidence links. Treat residual B1 settings as historical only. With missing ISRC alone, preserve listening and withhold sale admission for the affected offer. Rights evidence and original delivery approval remain separate. Reject any in-place generation-changing replacement after paid issuance.
7. [Quote matching](../../frontend/src/pages/subscriber/SubscriptionPaymentPage.tsx#L1151) permits missing quotes in test mode. [Checkout](../../frontend/src/pages/subscriber/SubscriptionPaymentPage.tsx#L638) can fall back to legacy confirmations. For sales-release SUBSCRIBE, both TEST and LIVE must reject missing or stale quotes and absent or mismatched server consent acknowledgement before provider entry. Bind the same member, order, quote and approved conditions at confirmation. Test each refusal with zero provider requests. Keep a separately validated zero-amount BILLING_AGREEMENT card change distinct.

## Commands and outputs

The reviewer read the handoff, REQ and three design pairs with Get-Content, confirmed the baseline with git rev-parse --short HEAD and checked relative links. The MA supplied separate local static observations. Reproduce with the [route collector pattern](../../scripts/deployment/test_sales_candidate_nginx.py#L122) across both controller directories, the WI026 DDL order and a ZIP read of build/libs/*-sales-candidate.jar.

- 168 scoped main method/path pairs plus two sales POSTs. These are review inputs. Runtime mappings and the proxy allowlist still require comparison. Six candidate resource-conditioned beans and 23 main Java files checking B2TestRelease.packaged() need mode-specific review.
- Preview JAR SHA-256 `4114bd9a696655400a0f7ef003da864a8c6abe058c686f9372199f04828fcbe3` contained byte-equal core and three candidate SQL files. This identifies only the local preview.
- The MA compared the ordered table names, DDL lines and direct parent sets with WI026. All 62 matched, 108 foreign keys with 90 distinct edges. Nine initial sales tables are empty and one derives verified recording data. Four in-memory comparison checks refused omission, duplication, an incorrect parent and copying an expected empty table.

## Future acceptance tests

No runtime tests were conducted in WI027. Preserve the release, environment, run identity, expected and observed counts and redacted results for each gate.

| Step | Required proof before advancing |
|---|---|
| Local builds | Check four separate clean outputs. Mixed markers, absent bean, wrong issuer, wrong storage, malformed contract and TEST OPEN each prevent admission. No provider call, worker dispatch or schema mutation in HOLD. |
| Local paths | Compare UI calls, actual app mappings and rendered proxy. Confirm both new POSTs, blocked trial routes, original denial without quota effects, active-track playback and range seeking, stable monitoring rules and stale-tab refusal. |
| Synthetic transfer | Exercise missing owners, unexpected files, expired authority, interrupted close, partial DDL and mismatched receipts. Require no repeated closure, charge, reset or stale account access. Prove one initialization, retained IDs, matched file bytes and restored post-launch activity. |
| Approved isolated TEST | Two members and an administrator, desktop and actual phone. Verify enrollment policy, authentication, five confirmations and separate renewal consent, matching callback, one resulting order and message per event, renewal and cancellation, review inputs and refund correction. Restrict download success fixtures to synthetic audio. Verify evidence ownership and original denial separately. |
| Pre-cutover | Confirm catalog, policy, processing approvals and external readiness. Verify capacity, scheduler ownership, independent monitoring, a missed-run alert, rollback exercise and final B2 safety restore. Freeze writers through protected closure. No unexplained transactions or pending cleanup. |
| First sales restore | Check authorized projection, application joins, fresh trial control, independent closure and atomic launch receipts. Reject revived rights or queued TEST effects. Restore under HOLD before limited acceptance. |
| Authorized LIVE | Bound scope and costs first. Reconcile charge, renewal, cancellation, partial and full refund, settlement, delivery, rights and mail. Prove a single scheduler owner and no new charge when promised delivery is unavailable. OPEN requires explicit acceptance. |

## Risks and rollback

A timeout after a possible external effect or closure requires reconciliation before retry. Only resume B2 if unchanged authority, data and task ownership are proven before irreversible action. After erasure or paid activity hold writes and recover a compatible sales lineage preserving current records. Never overwrite with pre-erasure data. No operational rollback is needed for this document change. No blocked successor in this REQ.
