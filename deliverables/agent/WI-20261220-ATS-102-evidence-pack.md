# Evidence Pack · WI-20261220-ATS-102

## Summary

The local sales rehearsal covers a synthetic initial purchase. The retained JAR differs from the release test classes and its admission rule cannot prove a renewed period.

## Scope / DoD Check

- [x] Compare application paths and service behavior to the retained release and dated completion records.
- [x] Identify a bounded local integration sequence, decisions, and external holds.

## Reference Documents (Tier 0–2)

[REQ-031](../user/REQ-20261220-ATS-031.md), [handoff](WI-20261220-ATS-102-handoff.md), [summary](../user/WI-20261220-ATS-102-summary.md). MA injection per `.claude/config/context-injection-rules.json`, sa, architecture and acceptance review.

| Tier | References | Use |
| --- | --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md | Decision boundaries and terminology |
| 1 | docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md | Role and release gates |
| 2 | docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md | Historical entry and evaluation |

## Evidence Pointers

2026-12-20 KST, Windows local, sa, main `207627434fa350a8908f9d4eb02d1115a9ce9496` plus modified and untracked files. Only the two WI-102 reports were added. Source paths below use the package `com/atstudio/atstudio` under the indicated Java tree.

- Release. [SalesRelease](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesRelease.java#L16) defaults to loopback HOLD. [RestrictedSales](../../src/salesRelease/java/com/atstudio/atstudio/config/RestrictedSales.java#L97) disables workers, generates transient JWT and billing key material on each launch and substitutes rehearsal policy bodies. It cannot prove persisted billing key recovery after restart. [IntegratedRoutes](../../src/salesRelease/java/com/atstudio/atstudio/config/IntegratedRoutes.java#L65) pins a per-version allowlist. [WI-057](WI-20261220-ATS-057-evidence-pack.md) is the 125-route baseline. Registration, email verification, approval, download and price decision account for the five subsequent additions.
- Identity. Main UserService.java lines 87–121 and 500–536 validate terms and privacy versions separately from optional marketing. Age is required there only for B2. [SalesJourney](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesJourney.java#L97) checks an exact synthetic individual including age and no marketing. Main EmailService.java lines 61–125 roll back sales verification submission failure and enforce one use. Lines 130–152 and 235–242 ignore a false password-reset submission result after replacing tokens. Test failed submission with an existing link and preserve the uniform public response. Resend, reset, social, profile completion, password changes, marketing writes and campaign publication remain held.
- Purchase. [WI-073](WI-20261220-ATS-073-evidence-pack.md) and [WI-080](WI-20261220-ATS-080-evidence-pack.md) cover synthetic monthly and annual STANDARD, consent, callback recovery and estimate checks. SalesJourney lines 110–136 permit only SUBSCRIBE on plan 1. Main BillingAgreementPrepareTransactionService.java line 266 and PaymentCommandTransactionService.java line 1628 require business certification. CompanyCertificationService.java lines 73, 114 and 245 have apply, resubmit and review logic, but these writes are held. Main UserSubscriptionService.java lines 135, 267 and 291 implement changes, cancellation and reactivation. No release write for them or billing agreement removal. [WI-087](WI-20261220-ATS-087-evidence-pack.md) exercised a cancelled state.
- Renewal. [WI-095](WI-20261220-ATS-095-evidence-pack.md) covers member pricing decisions. [WI-097](WI-20261220-ATS-097-evidence-pack.md) addresses stale retries, ambiguous responses and the old license period after the findings in WI-098/099. [SalesJourney.paidAccess](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesJourney.java#L155) demands SUBSCRIBE and initial period dates for member and delivery access. Main RecurringRenewalService.java line 91 can run a logical day. Candidate SalesOrderEvidence.java lines 209–266, SalesPeriodGrant.java lines 39 and 171, and SalesLicenseEvidence.java lines 43, 103 and 166 provide frozen terms, grants, correction and delivery history. Reuse these proofs and keep the initial quote, owner, approval, recording and time checks.
- Recovery and refund. Main PaymentRecoveryReadService.java lines 34–44 reads local outcomes. PaymentReconciliationService.java lines 162 and 278 address provider records. RestrictedSales lines 114–118 send cancel and lookup to inert port 1. SalesJourney lines 74–95 override issue, charge and delete only. Main AdminPaymentRefundService.java lines 96–166 and AdminPaymentEntitlementCorrectionService.java line 203 separate financial execution and rights correction. Candidate SalesRefundPolicy.java lines 194–301 rechecks reservation, prior successful refunds and later use. Preview is available. Refund, correction, incident, settlement and admin price writes remain held.
- Mail. [WI-005](WI-20261220-ATS-005-evidence-pack.md) separates outbox claim from a general-build SMTP test. RestrictedSales lines 158–174 allow JOURNEY billing capture only. Main mail/BillingMailDispatcher.java lines 18–74 requires an authenticated loopback relay and dispatch permission. Uncertain handoff enters UNKNOWN. Use synthetic transport in isolation and check one receipt per event, stale retry suppression and review before another attempt. No external delivery evidence for this build.
- Files and channels. Main DownloadService.java line 51 and release SalesRecordingController.java lines 126–148 bind delivery and recording checks. Ingestion, retry and removal are held. Channel request, status and new export are held despite existing management and historical reads. Main AdminWhitelistChannelService.java lines 113–154 do not prove external registration.
- Withdrawal. [UserService.withdraw](../../src/main/java/com/atstudio/atstudio/service/UserService.java#L179) separates B2 erasure, blocks pending charges and requests key cleanup. The ordinary path deletes downloads and licenses. Main entity/User.java lines 83–86 marks deletion and clears refresh state. Keep the route closed under [REQ-20261219-ATS-009](../user/REQ-20261219-ATS-009.md) pending post-withdrawal evidence, retention, remaining access, pending refunds and channel decisions. See [WI-023](../user/WI-20261220-ATS-023-summary.md) and [WI-024](../user/WI-20261220-ATS-024-summary.md) for publication, eligibility and operational gates.

## Commands & Outputs

Read-only PowerShell from repository root. Used `git branch --show-current`, `git rev-parse HEAD`, `git status --short --branch`, source searches and Python with bytecode generation disabled. Equivalent reproduction via `python -B -` follows.

```python
from pathlib import Path
from zipfile import ZipFile
from collections import Counter
import hashlib, sys
sys.path.insert(0, 'scripts/deployment')
import sales_integrated as si
inventory = si.policy(si.ROUTES.read_bytes())
allowed = set(Path('src/salesRelease/resources/pricing-routes.txt').read_text().splitlines())
print(len(inventory), len(allowed), allowed - inventory.keys())
print(Counter(v for k,v in inventory.items() if k not in allowed))
f, = Path('build/sales-journey18-java/libs').glob('*-sales-release.jar')
d = f.parent.parent / 'classes/java/main'
print(hashlib.sha256(f.read_bytes()).hexdigest())
with ZipFile(f) as z:
    print(z.read('BOOT-INF/classes/atstudio-sales-release-id'))
    jar = {k[17:]:k for k in z.namelist() if k.startswith('BOOT-INF/classes/com/atstudio/') and k.endswith('.class')}
    disk = {i.relative_to(d).as_posix() for i in (d/'com/atstudio').rglob('*.class')}
    changes = [k for k in disk & jar.keys() if z.read(jar[k]) != (d/k).read_bytes()]
    print(len(jar), len(disk), len(changes), disk ^ jar.keys())
```

171 inventory, 130 allowlisted, no extra. 41 held across financial and entitlement 18, identity and messaging 8, accounts and settings 6 including B2 consent, ingestion 3, channel 3 and certification 3. Five separate pilot and maintenance exclusions are outside the count. Admission remains conditional.

Retained `ats-local-18-20261220` SHA-256 `98f31dcac6efbce27ea677c12a1daef75b47a3b5174b4e9f81f28fd53ae770dd`. Both sets have 793 class paths, no unmatched path, 25 byte differences across BillingChargeResult, BillingNotices, ChargeVerification, OrderEvidence, PaymentCommandTransactionService, RecurringRenewalService, RenewalNoticeService, SalesLicenseEvidence and SalesOrderEvidence. This supersedes the historical byte comparison only for the current local outputs.

## Tests

No build or execution in WI-102. [WI-100](WI-20261220-ATS-100-evidence-pack.md) records 349 candidate and 164 release tests with 79 shared cases and no new boot JAR. These historical results do not establish a current packaged flow.

## Risks / Rollback

No external, runtime, database, schedule, Git or configuration changes. Withdraw only the two reports if needed. Keep HOLD and preserve historical bundles and unresolved transaction records.

## Follow-ups

WI-104 consolidates. First build a separately identified local package and compare byte identity. Pair web and relay, run disposable MySQL with one explicit synthetic renewal, verify both periods under the same license and no additional quota, deny gaps and inconsistent approvals, and inspect member and admin histories. Independently review monthly and annual, confirmed decline, uncertain lookup, cancellation, refund and notification cases before any external TEST decision. Prior local labels 15–19 belong to original 14. Original 15 remains a separate integration review and 18 stays on hold.
