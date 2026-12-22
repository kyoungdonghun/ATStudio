[WI HEADER]
WI ID: WI-20261222-ATS-021
REQ: REQ-20261222-ATS-007
Agent: se
Depends On: -
Blocks: -
[WI SUMMARY]
Why: B2 reset/verification requests rotate links even on a local quota refusal.
Scope (in/out): B2 account email flow only, during quota, timeout or duplicate denial. Check prior token remains usable when a replacement cannot be confirmed. Validate first signup outcome and preserve public privacy and existing semantics where compatible.
DoD: Verify using isolated in-memory DB, fix confirmed issues and retest.
Constraints/Forbidden: No production, personal information, outbound calls, scheduler, live DB, git write, prior artifacts, or further delegation. Keep sales trial and all unrelated changes.
[ACCEPTANCE CRITERIA]
Functional: Preserve predecessor on refusal, consume once, no retry, no account enumeration.
Performance: Bounded isolated local tests.
Quality: Gradle offline focused JUnit via test skill. No broad changes.
[INPUT POINTERS]
Tier 0: docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md
Tier 1: docs/policies/security-policy.md, docs/policies/quality-gates.md
Tier 2: docs/index.md, deliverables/user/REQ-20261222-ATS-007.md, deliverables/agent/WI-20261222-ATS-015-evidence-pack.md
Files: src/main/java/com/atstudio/atstudio/service/EmailService.java, src/test/java/com/atstudio/atstudio/service/VerificationRecoveryIntegrationTest.java, src/test/java/com/atstudio/atstudio/service/PasswordResetConsumptionIntegrationTest.java
[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261222-ATS-021-summary.md
Agent-facing -> deliverables/agent/WI-20261222-ATS-021-evidence-pack.md
Handoff Packet -> deliverables/agent/WI-20261222-ATS-021-handoff.md
[TRACEABILITY REQUIREMENTS]
Use create-wi-evidence-pack including references, commands, findings, scope, rollback, remaining risks and tests.
