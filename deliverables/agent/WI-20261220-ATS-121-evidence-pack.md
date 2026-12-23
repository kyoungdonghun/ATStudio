# Evidence Pack · WI-20261220-ATS-121

## Summary

Independent CR synthesis of original ⑭–⑰ on local Windows. First external TEST scope agreed and execution pending. Original ⑱ LIVE stays on HOLD. Earlier local 15–19 in the [baseline](WI-20261220-ATS-100-evidence-pack.md) belong to original ⑭.

## Scope / DoD check

- [x] Preserve [handoff](WI-20261220-ATS-121-handoff.md) and earlier evidence. Amend only the [approved REQ](../user/REQ-20261220-ATS-031.md), this pack and the [user summary](../user/WI-20261220-ATS-121-summary.md).
- [x] Reconcile route inventory, roles, exact archive identities, dated test reports and unresolved operational decisions.
- [x] Confirm final WI135 and WI139 evidence and validate cross-references. Local checks on December 20 KST, reporting completed December 21 KST.

## Reference documents

MA injection under `.claude/config/context-injection-rules.json`, cr, independent review, required tiers [0, 1]. No change to a gate, runtime, key, release receipt or test input.

| Tier | Handoff references | Use |
|---|---|---|
| 0 | docs/standards/{core-principles,documentation-standards,development-standards,glossary,frontend-standards}.md | Scope, terms, documentation, verification and UI contracts |
| 1 | docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md | Authority, confidentiality and dated evidence |
| 2 | docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md | Decision entry, evaluation and browser context |

The [November decision entry](../../docs/index.md#current-decision-entry) predates the [December baseline](../user/WI-20261220-ATS-049-summary.md), [first inventory](../user/WI-20261220-ATS-104-summary.md) and the following records. Role labels come from the handoffs. WI121 retains its assigned ID. Its initial inputs were 117, 119 and 120. Additional direct inputs are 122, 123, 124, 128, 129, 133, 135 and 139. WI124 also exercised 125/126. [WI133](WI-20261220-ATS-133-evidence-pack.md) transferred review of 134 to 139. WI139 also takes 140–144, including 144 for 143. The REQ maps the expanded dependencies.

| Role | Evidence by WI |
|---|---|
| qa-fe | [101](WI-20261220-ATS-101-evidence-pack.md) · [115](WI-20261220-ATS-115-evidence-pack.md) · [126](WI-20261220-ATS-126-evidence-pack.md) · [132](WI-20261220-ATS-132-evidence-pack.md) · [136](WI-20261220-ATS-136-evidence-pack.md) |
| sa | [102](WI-20261220-ATS-102-evidence-pack.md) · [123](WI-20261220-ATS-123-evidence-pack.md) · [131](WI-20261220-ATS-131-evidence-pack.md) |
| re | [103](WI-20261220-ATS-103-evidence-pack.md) · [109](WI-20261220-ATS-109-evidence-pack.md) · [111](WI-20261220-ATS-111-evidence-pack.md) · [118](WI-20261220-ATS-118-evidence-pack.md) · [120](WI-20261220-ATS-120-evidence-pack.md) |
| docops | [104](WI-20261220-ATS-104-evidence-pack.md) |
| se | [105](WI-20261220-ATS-105-evidence-pack.md) · [107](WI-20261220-ATS-107-evidence-pack.md) · [110](WI-20261220-ATS-110-evidence-pack.md) · [114](WI-20261220-ATS-114-evidence-pack.md) · [125](WI-20261220-ATS-125-evidence-pack.md) · [130](WI-20261220-ATS-130-evidence-pack.md) · [134](WI-20261220-ATS-134-evidence-pack.md) · [137](WI-20261220-ATS-137-evidence-pack.md) · [140](WI-20261220-ATS-140-evidence-pack.md) · [142](WI-20261220-ATS-142-evidence-pack.md) · [143](WI-20261220-ATS-143-evidence-pack.md) · [144](WI-20261220-ATS-144-evidence-pack.md) |
| qa-integ | [106](WI-20261220-ATS-106-evidence-pack.md) · [116](WI-20261220-ATS-116-evidence-pack.md) · [124](WI-20261220-ATS-124-evidence-pack.md) · [127](WI-20261220-ATS-127-evidence-pack.md) · [129](WI-20261220-ATS-129-evidence-pack.md) · [135](WI-20261220-ATS-135-evidence-pack.md) · [138](WI-20261220-ATS-138-evidence-pack.md) · [141](WI-20261220-ATS-141-evidence-pack.md) |
| cr | [108](WI-20261220-ATS-108-evidence-pack.md) · [113](WI-20261220-ATS-113-evidence-pack.md) · [117](WI-20261220-ATS-117-evidence-pack.md) · [119](WI-20261220-ATS-119-evidence-pack.md) · 121 (this pack) · [128](WI-20261220-ATS-128-evidence-pack.md) · [133](WI-20261220-ATS-133-evidence-pack.md) · [139](WI-20261220-ATS-139-evidence-pack.md) |
| qa | [112](WI-20261220-ATS-112-evidence-pack.md) · [122](WI-20261220-ATS-122-evidence-pack.md) |

## Evidence pointers

Windows, 2026-12-20 KST, `main` at `207627434fa350a8908f9d4eb02d1115a9ce9496` plus concurrent working files. Source and generated files differ from a clean checkout. No runtime identity inferred from Git.

### ⑭ Selling routes and member actions

- [Selling router](../../frontend/src/router/index.tsx#L170), [role checks](../../src/main/java/com/atstudio/atstudio/config/SecurityConfig.java#L63) and [held route inventory](WI-20261220-ATS-123-evidence-pack.md#exact-held-inventory). 58 named paths including 21 admin and 37 other, excluding the in-app wildcard. WI101 recorded 56 distinct page names including error screens. Route matching alone does not exercise the UI.
- Of 171 method/path pairs, pricing went from 130/41 to 132/39 after adding self-cancellation and reactivation. Only the pricing profile uses this manifest. Exclude B2-only trial consent and block immediate account deletion. Review the other **37** for release selection, controls and integration. All have controller mappings. No blanket enablement or new implementation count follows.
- WI123 groups after exclusions are 16 payments and entitlements, 8 authentication and messaging, 4 account and settings, 3 business certification, 3 media, 3 channel. Base roles are 24 administrator, 5 public entry, 4 authenticated self, 2 USER only, 2 business applicant. Five ADMIN paths outside the admin prefix are [user edit](../../src/main/java/com/atstudio/atstudio/controller/UserController.java#L103), [business review](../../src/main/java/com/atstudio/atstudio/controller/CompanyCertificationController.java#L128) and [upload, retry and deletion](../../src/main/java/com/atstudio/atstudio/controller/TrackController.java#L34). Public entry can still require a valid link or identity proof.
- Review payment method release, plan or cycle changes, price notices, refunds, settlement, corrections and unresolved provider outcomes first. A refund preview cannot settle an order. Then check recipient limits, reset and opt-out, account and settings authorization, business document access, media and licensing continuity, channel quota and export handling. [External channel registration](../../docs/design/usecase/whitelist.md#L6) remains manual. Production scope, social access, campaigns and real originals remain restricted pending decisions.
- WI108 established renewal-period and expiry behavior on an earlier build. WI113 verified reset failure rollback using H2 and mock delivery. WI117 corrected non-exact payment evidence. WI127 validated private monthly intake and evidence retention. WI128 fixed a reply/close race and verified three concurrent cases on MySQL. Paid withdrawal is immediate private intake followed by manual unused-term and refund review. It never implies erasure, automatic cancellation or refund. Decide retention of closed tickets and attachments before migration.
- The designated adult attestation in [SalesPcTest](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesPcTest.java#L96) does not cover general enrollment. Under-14 signup must be blocked. No minor purchase, no implementation of guardian approval for ages 14–18 until the client decides. General eligibility, terms, policy versions and retention require confirmation and separate validation.

### ⑮ Distinct releases, direct verification and limits

[SalesRelease](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesRelease.java#L16) defaults to loopback TEST HOLD. The opt-in PC branch in WI140 supersedes the entry-point absence observed in WI123. The local price ID uses “18” for a historical fixture, never as an operational milestone. At 23:54 KST both current archives passed ZIP integrity checks. Each matched its own complete 803-class disk tree byte for byte. The regular files under `BOOT-INF/classes/` differed only by release ID and presence of `pricing-routes.txt` on the pricing side. The five SQL files matched across archives. Equal class trees do not establish equal entry points, assets, runtime inputs or tests.

| Role and ID | JAR SHA-256 | Coverage boundary |
|---|---|---|
| Pricing `ats-local-18-20261220` | `6b8968b1b30ceab3e9501d18f397dbced2ff259a6967a0377d5b761310a36c0a` | 813 regular class-tree entries. Pricing manifest SHA-256 `c7c4e08b1550de854ae2626cd8b886252971ea6be6f68468098c1c45ef0e7f3e`. |
| PC `ats-pc-15-20261220` | `b35f382bb6c80d701e4d940a58000717f529a48ce1a533fae5f401437ddcbdaa` | 812 regular class-tree entries. Dedicated PC access, frontend and relay. |

- WI102/103 found 25 changed classes among 793. WI117 (`c72ee72b…`) and WI124/125 (`5c1cc4a7…`) predate later changes. WI141 (`5a306057…`) observed one mock issue and charge with one local verification and one receipt. Replay moved from HTTP 500 to 400 with a separate 409 check for unfinished orders. These are historical snapshots.
- WI129 demonstrated four mock submissions from a single batch call. WI130, 133 and 137 isolate one event and recipient. Seven mismatched proofs reproduced before the WI133 fix. A concurrent pair subsequently produced one mock call. WI142 checked the relay. WI144 checked interrupted preservation and disposal in separate synthetic directories. WI143 exercised an offline retained lifecycle with substituted console and transports. **Its bundle fingerprint is historical only.** No activation permission is issued by this pack.
- [WI135 final results](WI-20261220-ATS-135-evidence-pack.md#final-direct-observations) supersede the incomplete post-check of the first `bd368954…` build, which had lost its compiler reference. After a separate cache and a rebuild with the shared WI139 corrections, 57 local checks and five Chrome scenarios passed by 23:58:39 KST. Monthly withdrawal retained one private ticket and the purchase. Monthly and annual resume each preserved the license without another approval. Monthly and annual renewal each produced two approvals including purchase and two periods under one UUID. WI121 repeated the read-only four-pin `sales_pair_check.py` command from WI135 at 23:59:52. All four matched, including 155 served files, web SHA-256 `1e336bf37d0109a696cbf816e0d4ed5fdf9e3711da24a838c797bc60130b016f` and SQL SHA-256 `a3e48d573c644e85534ac56cab55f37a1828de65f5a18f6e01a1b98c2fb49c11`.
- [WI139 final review](WI-20261220-ATS-139-evidence-pack.md#findings-corrections-and-evidence) fixed overlapping preparations that created two orders, a KST date boundary and six comparison omissions. This demonstrated no duplicate charge. All seven contradiction cases then stopped disposal. Java 117, frontend 390 and Python 29 checks passed. The standalone archive test only queried readiness. Separate Chrome/MySQL fixtures substituted the SDK and provider, each with a single issue and approval plus two distinct local mail captures. Matched disposal preserved anonymous consumed state. A retained ledger alone cannot recover the transient encryption key.
- WI121 rehashed all 22 paths in `build/wi139/manifest.json` from disk, compared their SHA-256 values, serialized the sorted map as compact ASCII JSON and hashed the bytes. Result `5f2a319806a68e6a48379bd5a12acf18d968ab49ecc29247d90d9ab4da01c57d` matches the [WI139 review receipt](../../scripts/validation/sales_pc/reviewed.sha256). Repeat the review if any input changes.
- The agreed first external test is restricted to the designated adult present on the isolated PC, a single individual STANDARD monthly TEST order for KRW 9,900, one issue and one approval, one signup verification and one matching receipt to the same designated Gmail. [Mail guard](../../scripts/validation/sales_pc/pc_mail.py#L174) checks a same-day December 2026 KST monthly count of 0–998 plus operator confirmation of two no-cost submissions. This code limit is not a current allowance observation. [Operator](../../scripts/validation/sales_pc/pc_operator.py#L224) requires separate review and private inputs, guest window and a cap of 30 minutes or KST midnight, whichever comes first. No real SDK, merchant, TEST approval, SENS acceptance, inbox arrival or private reference check here.
- Compare the sole order and period, two claim/acceptance pairs and human confirmation of receipt and browser closure before [new local trial cleanup](../../scripts/validation/sales_pc/pc_database.py#L223). Keep anonymous outcome and consumed markers. Preserve unresolved evidence under restricted access. No replay, reissue, charge, resubmission or cleanup on ambiguity. No merchant or provider key deletion, lookup or refund. Separate scope is needed for other members, mobile, business, other plans, renewals, failed or uncertain payments, refunds, reconciliation, external delivery and final release regression.

### ⑯ Recovery, monitoring and capacity

WI111 and 119 restored 62 sales tables, one launch table and four files on the same disposable MySQL server, with eight corruption refusals and separate control checks. WI120 and 124 each exercised two launches, three simultaneous readers, 48 reads and two fresh logins. WI135 repeated 48 reads and two fresh logins over two boots in 35.318 s excluding setup and disposal. Read p95 was 87.99 and 116.09 ms. Its separate same-instance control restore passed again without starting the JAR. Session continuity and recovery after a crash remain untested. Watch tests replay synthetic observations. WI049 recorded PC receipts for December 13–15 and 19, failures before transfer for 16–18 and no next timer observed on the 20th. December 19 was the last selected date. No current backup or schedule inquiry. Still required are quiescent or consistent capture under writes, independent host and key recovery, retained evidence and jobs with a single owner, independent always-on monitoring and actual alert receipt, seven dated results, mixed workload, capacity, recovery objectives, costs and compatible failback.

### ⑰ Closure and migration

WI109/113 added refusals for residual payment material and contradictory evidence. WI118 connected genuine Java closure of synthetic users to a projection. WI119 corrected older release selection and the generator comparison after isolating MySQL metadata initialization. [Closure check](../../scripts/sales_migration/check_closure.py#L142) removed two synthetic signup owners, preserved one admin, six plans and two audio hashes, verified next user ID 42, initialized plays/downloads at 0/0 and recomputed track/album likes at 1/0. Duplicate closure and projection failed as intended. This fixture and the restoration drill used distinct data. External retirement and reconciliation were assumed. Confirm real closing date, notice, participant and retained records, settlement and key disposition, file ownership, latest safety restore, no held cases or pending files and client authorization before actual migration. Preserve cleansed recovery after erasure and all later sales writes. Never overwrite new transactions by switching to an older DB.

## Commands and outputs

Read-only `git branch --show-current`, `git rev-parse HEAD`, `git status --short`, PowerShell file checks and Python `-B` over local files. To reproduce the archive and inventory check from the project root, use this Python excerpt against the recorded files. Current builds can overwrite both output paths.

~~~python
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
import sys, re
sys.path.insert(0, 'scripts/deployment')
import sales_integrated as sales
pricing = sales.ROUTES.with_name('pricing-routes.txt').read_bytes()
inventory = set(sales.base.inventory())
held = inventory - set(pricing.decode().splitlines())
report = Path('deliverables/agent/WI-20261220-ATS-123-evidence-pack.md').read_text(encoding='utf8')
rows = re.findall(r'^\| `((?:POST|PUT|DELETE) /api/[^`]+)` \|', report, re.M)
assert len(rows) == 39 and set(rows) == held
assert len(held - {'POST /api/users/me/trial-consent', 'DELETE /api/users/me'}) == 37
trees = []
for folder in ('sales-journey18-java', 'sales-pc-java'):
    base = Path('build') / folder
    archive, = (base / 'libs').glob('*-sales-release.jar')
    with ZipFile(archive) as z:
        assert z.testzip() is None
        files = [n for n in z.namelist() if n.startswith('BOOT-INF/classes/') and not n.endswith('/')]
        tree = {n[17:]: z.read(n) for n in files}
        assert len(files) == len(tree)
        root = base / 'classes/java/main'
        disk = {n.relative_to(root).as_posix(): n.read_bytes() for n in root.rglob('*.class')}
        assert len(disk) == 803 and disk == {n: b for n, b in tree.items() if n.endswith('.class')}
        print(tree['atstudio-sales-release-id'], sha256(archive.read_bytes()).hexdigest())
        trees.append(tree)
assert trees[0]['pricing-routes.txt'] == pricing
assert {n for n in set(trees[0]) | set(trees[1]) if trees[0].get(n) != trees[1].get(n)} == {
    'atstudio-sales-release-id', 'pricing-routes.txt'}
~~~

## Tests and ownership

WI121 checked the local documentation on 2026-12-21 KST. The REQ and 44 handoff, summary and evidence triples yielded 133 files. All 698 distinct relative file references counted per source document resolved. The three WI121 deliverables also passed heading and line-target checks. The expanded dependency graph reaches the other 43 WIs. The editable target date occurs once in these three files.

MA supplied the following independent local checks dated December 20 KST. WI121 did not run builds, Gradle, browsers or services. Counts overlap and must not be aggregated as unique coverage or attributed to a later JAR.

- Frontend `vitest run --maxWorkers=3 --reporter=dot`, 23:36:01, 148 files, 2,280 passed in 133.78 s, jsdom/router warning. This run predates the final archives.
- Candidate `gradlew.bat --offline -PsalesCandidate=true --max-workers=2 test` with one `--tests '*.ClassName'` filter per class below. WI121 parsed all 41 `build/test-results/test/TEST-*.xml` roots, grouped filenames before the nested-class dollar sign, and summed tests/failures/errors/skipped. Suite start timestamps 23:46:30–23:46:41 KST. 22 top-level classes, 439 tests, zero failures, errors or skips. Service and domain checks do not prove availability of the 37 held routes.
- Payment and subscription filters were AdminPaymentEntitlementCorrectionServiceTest (18), AdminPaymentIncidentServiceTest (1), AdminPaymentReadServiceTest (2), AdminPaymentRefundServiceTest (13), AdminPaymentSettlementServiceTest (48), AdminSubscriptionCorrectionServiceTest (37), PaymentOperationAuditLogServiceTest (1), PaymentReceiptEvidenceServiceTest (12), PaymentReconciliationIncidentServiceTest (10), PaymentReconciliationServiceTest (15), PaymentReconciliationTransactionServiceTest (16), PaymentRecoveryReadServiceTest (3), SubscriptionServiceTest (6) and UserSubscriptionServiceTest (21).
- Other filters were AdminWhitelistChannelServiceTest (16), AuthServiceTest (17), CompanyCertificationServiceTest (36), CompanyCertificationTest (15), SiteSettingServiceTest (3), TrackServiceTest (37), UserServiceTest (79) and WhitelistChannelServiceTest (33).
- `python -B -m unittest discover -s scripts/deployment -p 'test_sales_*.py'` passed 35. The same discovery with `test_toss_sales_preflight.py` passed 6. Under `ATS_STOREFRONT_PRICING=18` the validation suite in `scripts/validation` first recorded WinError 10053 while testing HTTP 413 (one of 55). After the WI135 correction MA observed 57 of 57 at 23:50. Preserve the first failure.
- MA repeated the 34 watch tests and `python -B -u -m scripts.sales_migration.check_closure` successfully. See [WI119 commands](WI-20261220-ATS-119-evidence-pack.md#commands-and-tests). No real backup or users.

## Risks / rollback and follow-up

This reporting WI has no runtime rollback. Supersede the three named records together if findings change, retaining earlier evidence, consumed claims and the single editable planning date in the REQ. No time-based activation or client notice follows. Keep affected paths closed until their gates are individually satisfied. Original ⑱ remains on HOLD.
