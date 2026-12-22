---
version: 1.0
last_updated: 2026-12-22
project: ATS
owner: se
category: evidence
status: complete
---

# Evidence Pack for WI-20261222-ATS-005

## Summary and scope

Stage B standalone worker entry point, policy checks and offline packaging passed synthetic verification on Windows with Java 17.0.12 on 2026-12-22 KST. No deployed service, credentials, network, ledger, schedule or backup changes. No successor is blocked by this WI.

## Reference documents

[Handoff](WI-20261222-ATS-005-handoff.md) for se under .claude/config/context-injection-rules.json, [REQ](../user/REQ-20261222-ATS-002.md), [design section 2](../user/WI-20261222-ATS-003-summary.md) and [design evidence](WI-20261222-ATS-003-evidence-pack.md).

| Tier | Handoff pointers |
|---|---|
| 0 | docs/standards/core-principles.md, development-standards.md, documentation-standards.md and glossary.md |
| 1 | docs/policies/security-policy.md |
| 2 | docs/index.md and docs/templates/eval-report-template.md |

## Evidence pointers

- scripts/nhn_mail/Main.java lines 22–58 implement bounded strict JSON, single dispatch, silent exception handling and one output write.
- scripts/nhn_mail/Policy.java from line 39 verifies independent launcher pins. Lines 53 onward implement route and lookup constraints. Line 120 onward checks normalized templates and restricted content.
- Existing controls consulted in deploy/single-vps/restricted-mail/relay.py, deploy/single-vps/operator-mail/OperationalMailSubmit.java, scripts/validation/feature-trial/{SalesMailSubmit,SensTrialSubmit}.java and scripts/validation/sales_pc/pc_mail.py.
- scripts/nhn_mail/build.ps1 pins cached libraries and fixes JAR entry timestamps. [README](../../scripts/nhn_mail/README.md) defines IPC and the launcher's duties.

## Commands and tests

1. Ran the README build command in two fresh directories. Get-FileHash on nhn-mail.jar returned 760ED5906BBFCCF8BB73ACB75224B8FDBB57A2ED122212D6298DC835E03E0561 in both at this integration snapshot, including WI004 transport. This is local evidence only. Recalculate after any source or toolchain change.
2. Piped an empty JSON object to Main with each isolated build. Both returned REFUSED with empty attemptId.
3. The first integrated run failed at case 87 in the Windows child-process smoke test. WI006 replaced the wildcard argument with explicit JAR paths. Re-ran ./scripts/nhn_mail/test.ps1 and observed PASS 94 offline frames plus untrusted input, lost output and process refusal. See WI006 for subsequent fixture revisions.

## Risks and rollback

The injected exchange verifies local behavior only. No live credentials, delivery, external response contract, durable claims or trusted launcher were validated. Stage C must pin the build and provision configuration independently, impose a process deadline and reconcile ambiguous outcomes without retries. To roll back, omit the isolated build from further integration. No active service references it.
