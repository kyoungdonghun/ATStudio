# Evidence Pack: WI-20261222-ATS-006

## Summary
The local Java 17 worker passed 94 synthetic frame cases and three additional boundary checks on Windows on 2026-12-22 KST.

## Scope / DoD Check
- [x] Compile against the standalone JAR and pinned offline Jackson dependencies, execute Main.run with a fake exchange and exercise the packaged CLI with incomplete input.
- [x] Check wire construction, classifications, count of requests per invocation, input bounds, output fields and logging.
- [x] Use synthetic data only. No provider call, real credentials, deployment, backup state, scheduler or Git writes.

## Reference Documents (Tier 0-2)
Context pointers from [handoff](WI-20261222-ATS-006-handoff.md), assignee re, offline tests under .claude/config/context-injection-rules.json.

| Tier | Document | Reason |
|---|---|---|
| 0 | docs/standards/core-principles.md, development-standards.md, documentation-standards.md, glossary.md | Repository constraints and terminology |
| 1 | docs/policies/security-policy.md | Handling private material |
| 2 | docs/index.md, docs/templates/eval-report-template.md | Decision entry and evidence |
| Task | [REQ](../user/REQ-20261222-ATS-002.md), [design section 2](../user/WI-20261222-ATS-003-summary.md), [design evidence](WI-20261222-ATS-003-evidence-pack.md) | Approved worker boundary |

## Evidence Pointers
- [test.ps1](../../scripts/nhn_mail/test.ps1) builds in a unique temporary directory, compiles the test and passes an explicit child classpath.
- [OfflineTest.java](../../scripts/nhn_mail/test/OfflineTest.java) lines 28–122 use synthetic fixtures following EmailService.java, deploy/single-vps/restricted-mail/relay.py, scripts/deployment/b2_release_check/test_mail_046.py, scripts/validation/sales_pc/pc_mail.py, scripts/deployment/backup/alert_delivery.py and deploy/single-vps/operator-mail/OperationalMailSubmit.java.
- Lines 123–229 assert endpoint, secret argument, JSON field set, response metadata, malformed data, timeouts, rejection and no second exchange. Lines 230–268 cover request ID or grouping/date lookup, sequence zero, status codes, missing and multiple rows, and early hold when total count implies another page.
- Lines 269–354 cover policy rejection, 65536/65537-byte input, duplicate fields, untrusted input, lost output and subprocess refusal. [User summary](../user/WI-20261222-ATS-006-summary.md).

## Commands & Outputs
From repository root on Windows PowerShell 7 with JDK 17 run `pwsh -NoProfile -File scripts/nhn_mail/test.ps1`. Final local invocation via & ./scripts/nhn_mail/test.ps1 returned exit 0.

## Tests
- Initial case 32 exposed a transitional LOOKUP contract accepting title/body. WI005 removed these fields for lookup.
- Initial case 87 failed in the child process because the wildcard argument expanded before handoff, leaving Jackson unavailable. A path containing a literal wildcard also failed on Windows. An explicit list of built JARs fixed the child classpath.
- Final output was "PASS 94 offline frames + untrusted input + lost output + process refusal". Successful fake submissions exercised B2 1/3/10/17/21/23, TRIAL 1/10, OPERATOR 22/26 and PC 22.
- Local main HEAD 207627434fa350a8908f9d4eb02d1115a9ce9496 with uncommitted worker sources. Tested SHA-256 values follow.

| Source | SHA-256 |
|---|---|
| Main.java | 5F797813FDDCF7BF63A2B69FA934FA32D315D50438594DE81EC00E48C91BE8F0 |
| NhnClient.java | FDF9C67DB06261A3AEED712E998FE6B31C5EF5B2040D97703E01D4F368449457 |
| Policy.java | 1AAB72ADCD499A490E30C8B8AD374C3F49512D3822545D4FD213E5258E25F8F4 |

## Risks / Rollback
The fake exchange checks arguments at the transport boundary. Real HTTPS headers, network timeouts, provider responses, actual delivery, trusted launcher integration and persistent deduplication remain unverified. The child CLI exercised refusal only. To revert test changes remove only scripts/nhn_mail/test.ps1 and scripts/nhn_mail/test/OfflineTest.java while retaining evidence.
