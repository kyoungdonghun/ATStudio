# Evidence Pack for WI-20261212-ATS-019

2026-12-12 KST · qa-integ · Windows · [Handoff](WI-20261212-ATS-019-handoff.md) · [REQ003](../user/REQ-20261212-ATS-003.md) · [Summary](../user/WI-20261212-ATS-019-summary.md)

## Summary and scope

- [x] No source mapping loss across five historical snapshots. Separate proxy reachability, role authorization, B2 restrictions and provider dependencies.
- [x] Local synthetic checks only. Added this pack and the summary. Isolated generated output under build/WI-20261212-ATS-019. No application or VCS changes.
- Checkout main at 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 plus shared edits. Local build/libs classifier SHA-256 1b233fca4af453420cc548984fe6019303b3fe5b425f24493fcc06bfbbb8ca4b differs from the WI016 historical hash. See WI020 for artifact selection. These tests target freshly compiled sources and synthetic marker conditions.

## Reference documents

Handoff pointers for qa-integ per .claude/config/context-injection-rules.json. Tier 0 core principles, development and documentation standards, glossary. Tier 1 security policy and quality gates. Tier 2 docs/index.md, docs/ui/atstudio-front-list.md, REQ001–003, WI001–017 evidence index with WI002, WI005, WI011, WI014–016 checks, WI-20261123-ATS-005 and WI-20261124-ATS-001 summaries, frontend/src, src/main and scripts/deployment. No React edits.

## Evidence pointers

| Snapshot | Distinct verb and sample path pairs | Missing in candidate | Matched by candidate proxy |
|---|---:|---:|---:|
| 5328482 and 7eae086 each | 152 | 0 | 150 |
| f0c73d4 and 58b1011 each | 154 | 0 | 152 |
| 0d2299e | 173 | 0 | 167 |
| Working tree | 174 | — | 168 |

The 174 include one listening thumbnail route outside /api. Exclude SPA forwards. scripts/deployment/b2_nginx.py:76–168 excludes GET /api/admin/storage-integrity and /api/admin/tracks/audio-analysis/dry-run (no matching current UI call found), three listening-catalog actions and the listening thumbnail handler. The latter has a separate static file rule. Selling API checks cover 132 sample paths including POST /api/users and the new POST /api/users/me/trial-consent. Method matching does not establish authorization, payload compatibility or native proxy behavior.

Java pointers relative to src/main/java/com/atstudio/atstudio.

- config/SecurityConfig.java and security/JwtAuthenticationFilter.java:82–110 enforce role and membership. Pending users retain public reads, login/refresh handling, logout, own profile read, withdrawal and consent. service/B2TrialService.java:75–107 excludes unregistered ordinary identities and preserves eligible administrators.
- config/B2TestRelease.java:21–59 requires password signup policies, sales mode, authenticated external SMTP, billing dispatch, background jobs, TEST credentials, encryption and matching endpoints. service/UtilService.java:254 and service/auth/OAuth2Service.java:68 disable Google, Kakao and Naver even if configured.
- service/B2TrialService.java:189–220 protects original PILOT grants through the final KST day. BillingAgreementApplicationService:102,201 and UserSubscriptionService:123,232,253 call requireBilling. DownloadService:55–57 checks entitlement. SubscriptionScheduler:64 and RecurringRenewalService:89–116 scan due ACTIVE agreements at midnight in the configured zone, default Seoul, subject to trial worker admission. New eligible TEST agreements can renew.
- service/campaign/CampaignService.java:79 and CampaignDispatcher.java:11–19 separate publication from dispatch. APP_MAIL_CAMPAIGNS_DISPATCH_ENABLED defaults false. PaymentReconciliationIncidentService:368–380 uses PAYMENT_RECONCILIATION_NOTIFICATION_ENABLED, also false by default. B2 operator notices use app.mail.billing.contact-email via service/mail/BillingMailOutbox.java:31,81–84. No effective host values verified.
- controller/AdminStatsController.java:20 and AdminSettingController.java:19 allow ADMIN stats and edits. The proxy restricts settings to COMPANY_CERT_GUIDE. frontend/src/pages/admin/UserManagePage.tsx:351–360 disables the role selector only for self. service/UserService.java:349 rejects role changes for enrolled trial users. AdminWhitelistChannelService:191,250–264 limits notes and export access. Do not relax these safeguards to match controls.

## Commands and tests

Ran git status -sb, git rev-parse HEAD, git diff 7eae086 on SecurityConfig, Get-FileHash build/libs/*-b2-test.jar and python -B - with the inventory below. Combine the five refs as shown for reproduction. The original runs used groups of three and two.

```python
import subprocess as sp,pathlib as pl, re, sys
sys.path.insert(0,"scripts/deployment")
from test_b2_nginx import B2Contract as T
T.setUpClass()
p="src/main/java/com/atstudio/atstudio/controller"
def inventory(ref):
 if ref:
  paths=sp.check_output(["git","ls-tree","-r","--name-only",ref,p]).decode().splitlines()
  files=[(x.split("/")[-1],sp.check_output(["git","show",ref+":"+x]).decode()) for x in paths if x.endswith("Controller.java")]
 else: files=[(x.name,x.read_text(encoding="utf8")) for x in pl.Path(p).rglob("*Controller.java")]
 result={}
 for name,source in files:
  if name=="SpaForwardController.java":continue
  base=re.search(r'@RequestMapping\("([^"]+)"\)',source)
  for verb,suffix in re.findall(r'@(Get|Post|Patch|Put|Delete)Mapping(?:\((?:\s*value\s*=\s*)?"([^"]+)")?', source):
   path=(base[1] if base else "")+suffix
   path=path.replace("{provider}","NAVER").replace("{key}","COMPANY_CERT_GUIDE").replace("{orderID}","ATS-BILL-20261212-ABCD1234")
   path=re.sub(r"\{\w+}","42",path)
   result[verb.upper()+" "+path]=name
 return result
now=inventory(None)
denied={k for k in now if not any(k.split()[0] in v for v,b in T().matches(k.split()[1]))}
print(len(now),sorted(denied))
for ref in ('7eae086','58b1011','0d2299e','5328482','f0c73d4'):
 old=inventory(ref)
 print(ref,len(old),'lost',old.keys()-now.keys(),'denied',old.keys()&denied,'new',sorted(now.keys()-old.keys()))
```

```powershell
python -B -m unittest discover -s scripts/deployment -p test_b2_nginx.py
$base='build/WI-20261212-ATS-019'
New-Item -ItemType Directory -Path $base -ErrorAction Stop | Out-Null
Set-Content -Encoding ascii -Path "$base/isolated.gradle" -Value "allprojects { layout.buildDirectory = file('$base/out') }"
.\gradlew.bat --offline --project-cache-dir "$base/cache" -I "$base/isolated.gradle" --max-workers=1 -Pb2Test=true test --tests '*B2Trial*Test' --tests '*B2TestReleaseTest' --tests '*SecurityFilterChainTest' --tests '*SignupPolicyBindingIntegrationTest' --tests '*SubscriptionSchedulerTest' --console=plain *> "$base/gradle.log"
Get-Content "$base/gradle.log" -Tail 9
```

Use a fresh output directory on replay. Eight proxy contracts passed. Gradle succeeded. XML under out/test-results/test shows 75 passed, zero failed, errored or skipped. B2TestRelease 27, SecurityFilterChain 23, B2TrialConsentIntegration 3, B2TrialErasureGuard 5, B2TrialWorker 6, B2TrialCampaign 2, SignupPolicyBindingIntegration 3 and SubscriptionScheduler 6. No end-to-end provider check.

## Risks and rollback

Review conditional business uploads, settings access, role picker, campaign dispatch and notification recipients before release. No external effects, data processing, deployment or production checks. Withhold the two reports and isolated build output to revert this assessment. No dependent WI.
