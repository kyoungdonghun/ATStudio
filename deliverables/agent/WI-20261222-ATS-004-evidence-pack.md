---
version: 1.0
last_updated: 2026-12-22
project: ATS
owner: se
category: evidence
status: complete
---

# Evidence Pack WI-20261222-ATS-004

## Summary and scope

Implemented NHN Email v2.1 submission and unique lookup in the independent Java 17 worker. Local checkout on main at 2076274 with existing changes, 2026-12-22 KST. See the [REQ](../user/REQ-20261222-ATS-002.md), [handoff](WI-20261222-ATS-004-handoff.md) and [summary](../user/WI-20261222-ATS-004-summary.md).

- [x] Single exchange per validated input, fixed endpoint, bounded response and narrow output.
- [x] Separate submission and lookup. Preserve valid request IDs on ambiguous structured 2xx submissions.
- [x] Integrated fake exchange regression with WI005 and WI006.

## Reference documents

Handoff context under `.claude/config/context-injection-rules.json` for se implementation.

| Tier | Input | Purpose |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope, Java conventions, delivery format |
| 1 | docs/policies/security-policy.md | Private input and restricted output |
| 2 | docs/index.md, docs/templates/eval-report-template.md | Evidence and scope |
| Design | [WI003 section 2](../user/WI-20261222-ATS-003-summary.md), [reference record](WI-20261222-ATS-003-evidence-pack.md) | Provider contract and MA clarifications |

## Evidence pointers

[NhnClient.java](../../scripts/nhn_mail/NhnClient.java) is the only implementation file in WI004.

- `https` and `LimitedBody` use a fresh HTTP/1.1 client without redirects or proxies, a 4 s connection timeout, 10 s request timeout and 11 s future wait. The subscriber checks chunks before accumulation. No application retries.
- `execute` uses one receiver, explicit MRT0 for general mail and one of two lookup selectors. UTF-8 decoding, duplicate key checks, trailing data checks, depth and size limits precede interpretation. Main maps transport and parsing exceptions to UNKNOWN.
- `submission` checks header and recipient independently. Recognized header validation failures without data and explicit nonzero recipient results are rejected. HTTP failures and conflicting evidence remain unresolved.
- `lookup` requires one row and totalCount exactly one. A second page already disqualifies uniqueness. Check sender, group, recipient, date range, status and any known request ID and sequence. MATCHED does not certify inbox delivery.

## Commands and tests

The standalone Java 17 compile used `javac --release 17 -Xlint:all` with the cached Jackson jars listed in [build.ps1](../../scripts/nhn_mail/build.ps1). A local JShell diagnostic could not load its runtime classes. A temporary Java source-mode harness instead subscribed to LimitedBody with a dummy Flow.Subscription, then supplied two buffers totaling 262144 or 262145 bytes. The first completed and the second cancelled and completed exceptionally. No server was involved.

First integrated run rejected by assertion 32 because the in-progress WI005 policy still allowed body fields on lookup. After the policy correction the child JVM lacked Jackson at case 87. WI006 corrected classpath handling. Reproduction from the project root with `& ./scripts/nhn_mail/test.ps1` returned `PASS 94 offline frames + untrusted input + lost output + process refusal` on the reviewed revision.

## Risks and rollback

No provider traffic, credentials, live changes, scheduled work or Git writes. Tests cannot establish live provider schema, network behavior or delivery. Keep worker disconnected until C implements protected launcher bindings, durable claim checks and reconciliation. Withhold this worker to roll back. Keep existing relay and backup files unchanged. No successor blocked in this REQ.
