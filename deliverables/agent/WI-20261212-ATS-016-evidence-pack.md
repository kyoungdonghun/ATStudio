# WI-20261212-ATS-016 · Local acceptance decision

2026-12-12 KST · qa-integ · Windows workspace on main, 0d2299e plus approved local changes. [Handoff](WI-20261212-ATS-016-handoff.md) · [Request](../user/REQ-20261212-ATS-002.md) · [Summary](../user/WI-20261212-ATS-016-summary.md).

## Decision and references

- [x] Accept the local synthetic candidate within REQ002. The real roster, production configuration, trial closure, restoration and sales release remain unapproved and unexecuted.
- [x] Reviewed the seven [WI010 cases](WI-20261212-ATS-010-evidence-pack.md), [decision record](../../docs/adr/ADR-20261212-001-b2-trial-membership.md), owner evidence and final independent recheck. Tier 0 core principles, development, documentation and glossary. Tier 1 security and quality policies. Tier 2 docs/index.md, WI004/WI008 baseline, WI010, React guidance, schema and currently modified application and test sources.
- [x] Updated the request progress and retrospective and wrote this summary and evidence. Preserve earlier acceptance records. No release or external action is part of WI016.

## Acceptance matrix

| WI010 | Observed local outcome | Evidence owner |
|---|---|---|
| 1. Cohort | The independent synthetic roster requires all 30 valid nonrenewing users with unchanged grants and usage. A mismatched balance aborts enrollment. No inferred admission or migration of admins, other test users or paid rights. | [WI011](WI-20261212-ATS-011-evidence-pack.md) |
| 2. Access | Public access and essential exit actions remain available before reconfirmation. Protected operations fail for pending users, including restored sessions. Reused IDs do not inherit earlier trial credentials. Stale responses cannot rotate, revoke or replay another tab's credentials. | WI011, [WI013](WI-20261212-ATS-013-evidence-pack.md), [WI015](WI-20261212-ATS-015-evidence-pack.md) |
| 3. Consent | Required age declaration, terms and collection agreement bind to current versions. Missing policy and stale acceptance fail closed. Marketing remains optional, opt-out revokes an earlier opt-in and duplicate acceptance is idempotent. | WI011, WI013, [WI014](WI-20261212-ATS-014-evidence-pack.md) |
| 4. Grant timing | Last KST minute and following midnight tested for the original end date. No renewal, quota reset or download after expiry based solely on an old license. A separate new right requires matching order and payment evidence. | WI011, WI014 |
| 5. First event | Withdrawal, closure and overlapping operations deny further use and scheduled work. Known local preparation without a provider attempt is distinguished from an uncertain charge. Unclear outcomes remain on hold and cannot silently trigger a retry. | [WI012](WI-20261212-ATS-012-evidence-pack.md), [WI017](WI-20261212-ATS-017-evidence-pack.md), WI015 |
| 6. Inventory | Old identity absent in 14 browser-fixture tables before verified fresh signup. MySQL checks cover additional owned records, channels and CSV rows, delayed attachments, unverified accounts and protected unrelated data. Unknown ownership and external copies still require review. | WI011, WI012, WI014, WI015 |
| 7. Recovery | Synthetic dump restoration and independent replay block stale access and repeated provider cleanup. Original catalog and related assets remain intact. Pre-enrollment snapshots without trustworthy identity evidence cannot be admitted by fabricating a new roster. | WI011, WI012, WI015 |

## Results by suite

These sets overlap. No global test count is claimed.

| Owner | Checked results |
|---|---|
| WI011 | 322 broader regression cases before final replay refinements, 14 final focused cases, 3 isolated MySQL admission cases. 43→49→52 migration and fresh schema matched with the same 15 pre-existing synthetic rows and one control row. SELECT-only startup used the final B2 JAR. |
| WI012 | 5 guard tests and isolated MySQL enrollment, withdrawal, restore and closure rehearsal including temporary database disposal. The later WI011 erasure2 check verifies the combined changes. |
| WI013 | 133 Vitest files, 1,782 passing tests after review. Type, lint, format and B2 build checks. |
| WI014 | Four Chrome viewport × billing period combinations. Two completed loopback H2 fixture runs. 751 application classes and B2 marker match WI011 JAR SHA-256 ba55fa39ef11404673ce8e7d9067e807206e58d029fd10c8efde86ad8d8e9f75. Two synthetic charges per pair, no additional charges or external sends. |
| WI015 | Independent rerun of 82 server cases, 88 UI cases and 8 proxy contracts. Separate 16-case in-memory predicate study. Reviewer verified the corrections in the working tree. |
| WI017 | 94 scheduled-work, outbox and reconciliation cases across 11 suites. Non-participant queues remain untouched and key cleanup cannot create a post-erasure notification for a blocked owner. |

## Checks, limits and rollback

Checked the supplied local results and the workflows referenced above. git diff --check passed for tracked application and fixture paths. The build receipts remain ignored, no staged files were present and the two integration listeners were closed. Scoped text checks covered the added trial sources and delivery documents. This is not a release-wide secret audit.

Before admission, reconcile the actual independent roster and grant usage, obtain current versions and approved policy copy, check the migration, arrange single-writer coordination and rehearse the operational closure and restore commands. The implementation supplies internal services and local rehearsals. No production command or timer has been installed. Reconcile unowned channel snapshots separately. New B2 exports omit admin notes, and keyword history is tied to that administrator and process. Restarting invalidates previous keyword lookups.

Protect the latest independent roster seal and exclusion history outside backup roots. Rollback of both DB and history cannot be detected from those artifacts alone. Keep restored copies offline with all sends disabled until the latest authoritative head and deletion exclusions have been applied and checked. Explicitly account for downloaded files, other devices, mailboxes, external vendors, logs, old snapshots and any retention exceptions with their own basis and deadline. A blocked account is not proof of erasure.

Before routing a normal sales binary, require confirmed final closure against the original enrollment evidence, zero b2_trial_members, zero b2_trial_file_cleanup, no outstanding eligibility, file, provider or notice holds and no inherited passwords or rights. Reconcile protected admins, other users, paid rights, original media and links. Token separation alone cannot protect an uncleared password account. After admission, withhold traffic and preserve the latest exclusion authority during rollback. Never restore deleted identities or replay sends or charges. No production data, external payment, mail, enrollment, backup, track 221, deployment or Git write was involved in this request.
