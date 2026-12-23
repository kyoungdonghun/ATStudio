# Evidence Pack for WI-20261220-ATS-125

## Summary and DoD

REQ-20261220-ATS-031 original 14. Local se review on 2026-12-20, main 207627434fa350a8908f9d4eb02d1115a9ce9496 with pre-existing changes. WI-102 identified destructive evidence cleanup. WI-113 precedes this packet.

- [x] Guard sales withdrawal before the first account mutation.
- [x] Keep one private active review per user for matching submissions and retain the ordinary response and review workflow.
- [x] Verify selected service tests and build the local release after WI-117 released the build directory.

## Reference documents

Handoff WI-20261220-ATS-125, se, .claude/config/context-injection-rules.json. Packet pointers follow.

- Tier 0 docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md
- Tier 1 docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md
- Tier 2 docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md

## Evidence pointers

Under src/main/java/com/atstudio/atstudio, service/UserService.java withdraw rejects sales archives before billing, account, license or download changes. This applies to all sales accounts to preserve historical evidence regardless of current plan. No change to B2 erasure or ordinary cancellation logic.

service/QuestionService.java salesWithdrawal, createQuestion and deleteQuestion use the exact Korean title and body with PRIVACY_DELETION. UserRepository.findByIdForUpdate serializes the first insert. repository/QuestionRepository.java uses a locking read scoped to owner, category and OPEN or IN_PROGRESS. Java string equality avoids merging unrelated content under database collation. A duplicate returns the existing private response before events. Owner and admin deletion is denied while active. Admin status and answer flows stay intact. No schema or endpoint changes.

## Reproduction and results

Local Windows PowerShell, JUnit 5. First compileTestJava failed on ambiguous delete(any()). Narrowed to any(Question.class) in QuestionServiceTest. The following corrected run passed.

```powershell
Set-Content -Encoding ascii build/wi125.init.gradle "allprojects { afterEvaluate { layout.buildDirectory.set(layout.projectDirectory.dir('build/wi125')) } }"
$env:ATS_SALES_RELEASE_ID='ats-local-18-20261220'; .\gradlew.bat --offline -I build/wi125.init.gradle -PsalesRelease=true test --tests '*QuestionServiceTest' --tests '*UserServiceTest' --tests '*SalesReleaseTest'
$env:ATS_SALES_RELEASE_ID='ats-local-18-20261220'; .\gradlew.bat --offline -PsalesRelease=true --max-workers=2 bootJar; if ($LASTEXITCODE -eq 0) {Get-FileHash build/sales-journey18-java/libs/*.jar | Format-List}
```

build/wi125/test-results/test XML reports 129 passed, zero failed, errors or skipped. QuestionServiceTest 40 including both active statuses and unrelated content, UserServiceTest 79 including zero mutation interactions, SalesReleaseTest 10. Sales mode mocked for focused service assertions. Local bootJar SHA256 5C1CC4A705970E4FA0A3C789568170F281D9C871958CFEDDB4768023EB026D01.

## Risks, rollback and follow-up

WI-127 should check the UI literal contract. Text drift produces a separate ordinary privacy ticket. Closed and resolved tickets follow ordinary retention behavior. No concurrent database, browser, B2 runtime, deployment, provider, mail or actual withdrawal tested here. Manual review must establish unused term and refund eligibility. No automatic entitlement, cancellation or refund. Keep direct withdrawal closed during rollback, remove only these service, repository and paired test changes together with the corresponding UI entry, then rebuild offline. Preserve tickets.
