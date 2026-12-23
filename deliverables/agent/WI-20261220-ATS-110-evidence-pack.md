# Evidence Pack: WI-20261220-ATS-110

## Summary and scope
2026-12-20 KST, se, REQ-20261220-ATS-031 item 14C. Sales password reset issuance now rolls back on unconfirmed submission. Local branch main at 207627434fa350a8908f9d4eb02d1115a9ce9496 with pre-existing edits, including EmailService verification changes.

## Reference documents
Injected pointers per WI-20261220-ATS-110-handoff.md and .claude/config/context-injection-rules.json, se, service fix.
- Tier 0 docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md
- Tier 1 docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md
- Tier 2 docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md
- Context WI-20261220-ATS-102-evidence-pack.md line 27, WI-100 and REQ above.

## Evidence pointers and DoD
- [x] src/main/java/com/atstudio/atstudio/service/EmailService.java:130-158. Keep the user lock, mark issuance rollback-only if submission fails in sales mode. No new logs. The sole main caller controller/AuthController.java:72-79 still returns one generic result. Unknown email skips submission.
- [x] src/test/java/com/atstudio/atstudio/service/PasswordResetConsumptionIntegrationTest.java:127-184. Independent Spring transactions on H2, mock sales flag and NCP transport, synthetic owners and encoder. Confirm original link usable once, failed replacement invalid, other owner unchanged, successful replacement usable, legacy non-sales behavior unchanged.

## Commands and tests
```powershell
.\gradlew.bat --offline --max-workers=2 -PsalesCandidate=true test --tests "*PasswordResetConsumptionIntegrationTest" --tests "*EmailServiceTest"
```
- Before fix with first regression added, 1 failed of 22. Presence of [original, replacement] was [false, true] at assertion line 142 instead of [true, false].
- After fix and two additional controls, 24 passed, zero skipped. build/test-results/test XML for EmailServiceTest (18) and PasswordResetConsumptionIntegrationTest (6). Local candidate compilation only.

## Risks and rollback
No live delivery, artifact marker, HTTP timing, MySQL or production validation. An unacknowledged message can still arrive with an invalid link. No automatic retry. Keep recovery routes held. A future outer transaction would need to account for rollback-only propagation. To undo, remove the TransactionAspectSupport import and restore only the reset send call, reverse WI110 test hunks, retain existing edits. WI112 owns integration follow-up.
