# Evidence Pack · WI-20261212-ATS-020

2026-12-12 KST · SA · Windows main 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 with shared working changes. [Handoff](WI-20261212-ATS-020-handoff.md) · [Approval](../user/REQ-20261212-ATS-003.md) · [Summary](../user/WI-20261212-ATS-020-summary.md)

## Summary and scope

- [x] Staged and verified the locally accepted TEST pair in a new ignored folder. Release decision **HOLD** pending the operator checks below.
- [x] Identified stale defaults, independent backup and restore constraints, configuration, smoke tests and rollback. No build cleanup, install, credential access, remote observation, provider operation or data migration.

## Reference documents

Handoff pointers under .claude/config/context-injection-rules.json for SA release preparation. Tier 0 docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md. Tier 1 docs/policies/{security-policy,quality-gates}.md. Tier 2 docs/index.md current entry, docs/ui/atstudio-front-list.md, React guidance, REQ001–003 and December 12 WI001–017 evidence. WI001 owns backup observations. WI002–009 document earlier candidates, proxy, schema and drafts. WI010–017 and [ADR](../../docs/adr/ADR-20261212-001-b2-trial-membership.md) supersede the admission assumptions. See [WI016](WI-20261212-ATS-016-evidence-pack.md) for prior local tests.

## Evidence pointers and reproduction

New local files under [WI020](../../build/WI-20261212-ATS-020/) are disposable and ignored by Git. Only candidate/backend and candidate/frontend contain release bytes. Keep check.py and SHA256SUMS outside the web root. Do not use the project root, build/libs (WI004 B2 SHA starts 1b233fca), frontend/dist (November), WI009 screenshots, WI013/b2-final, ordinary JAR or a wildcard. The checkout alone cannot identify this release.

| Input or output | SHA-256 |
|---|---|
| build/WI-20261212-ATS-011/out/libs/ATStudio-0.0.1-SNAPSHOT-b2-test.jar → backend, same name | ba55fa39ef11404673ce8e7d9067e807206e58d029fd10c8efde86ad8d8e9f75 |
| build/WI-20261212-ATS-013/b2-verified → frontend, WI014 canonical 152-file manifest | 6042410106bcc10330e475669315b9291acdc5abdbe07d16eec15d261ab0c903 |
| frontend/index.html | 55107e8e7983fcd98d81413cdbf59f005e68a6f155c2c688b337207ad1d86348 |
| SHA256SUMS covering 153 paths relative to candidate | 91476bd94b8a05fd8c316bb750471700864e3741b8bff4f665e8ba8d499930d6 |
| check.py and scripts/validation/verify_b2_wi020.py (observed CRLF bytes) | dee672eebd9b668c4736553bd9f4145952d85370bc86aaff203dbe627a700931 |

From repository root in PowerShell, verify the two file hashes above before running code. The one-time preparation command used the checker with --prepare against an absent candidate folder. Repeat only the read-only checks below. The inventory hashes UTF-8 rows sorted by relative POSIX path with lowercase SHA-256, two spaces, path and LF.

```powershell
Get-FileHash scripts/validation/verify_b2_wi020.py,build/WI-20261212-ATS-020/SHA256SUMS
python -I -B scripts/validation/verify_b2_wi020.py
python -I -B -m unittest discover -s scripts/deployment -p test_b2_nginx.py
Get-FileHash scripts/database/manual-wi007-billing-mail.sql,scripts/database/manual-wi20261203*.sql,scripts/database/manual-wi20261212-011-b2-trial.sql,scripts/deployment/b2_nginx.py,src/main/resources/schema.sql
```

Preparation and second read passed. ZIP CRC, marker, 751 compiled classes, no FixedTrack221 entries, default and acceptance YAML, schema and seed identical to local main resources. Only 94 JS, 57 CSS and one HTML in the UI. Every asset matched one synthetic proxy rule. Eight offline proxy tests passed. Targeted UI pattern search found no Toss key shapes, private key headers or inline source maps. No external environment files, logs, database dumps or review copies were added. These are bounded checks. No full secret audit, source rebuild, live nginx or application start.

The [preserved checker](../../scripts/validation/verify_b2_wi020.py) also passed against this copy. If the entire WI020 folder is absent, first restore the exact WI011 and WI013 inputs above, then use the following once. A clean can remove those inputs too. A changed digest requires review.

```powershell
New-Item -ItemType Directory -Path build/WI-20261212-ATS-020 -ErrorAction Stop
python -I -B scripts/validation/verify_b2_wi020.py --prepare
```

## Preconditions for a separately approved cutover

1. Freeze candidate, prior app, proxy, UI, effective service overrides and protected asset inventory with operator receipts. Compare real release identities, catalog, admin, paid grants, media, attachments, evidence URLs, queues and storage headroom before writes. Isolate outgoing tasks and traffic. Retain a verified fresh safety copy under the existing retention and cost authority.
2. [WI001](WI-20261212-ATS-001-evidence-pack.md) measured receipts and snapshots for December 5–11 only. scripts/deployment/backup/daily_native/daily_job.py:24–25,117,137 binds a dated policy and baseline. full_restore_prep/full_stage.py:92 binds 43 tables and a historical snapshot. Require a successor schedule, PC observer, failure alert and signed receipt checks, and a new validated isolated restore covering the actual 52-table snapshot, media, private files, release and independent ledger replay. Verify counts, hashes, deleted identity denial and retention before opening. Never bypass the old pins. No future run proven.
3. Compare actual DDL and data with [WI006](WI-20261212-ATS-006-evidence-pack.md). Its four manual SQL hashes still match in the documented order, 43→44→46→49→49. The final manual-wi20261212-011-b2-trial.sql SHA-256 is 8058db7b43f0e5f2003aadea116bcbdf286d2bfbd56623c7c96b8b529ffbdd72, adding three tables and one control row. Reference schema.sql SHA-256 is 582e467cb43f5bdc356eb7d4709facf6d5e81f2f6b1051a3aef97dcd71705eca. Compare [WI011](WI-20261212-ATS-011-evidence-pack.md) normalized DDL and retained rows. No automatic seed, reset, blind retry or assumption that a partial DDL batch rolled back.
4. Verify B2TestRelease.java against effective overrides. Disable listening and pilot modes, enable password login, bind approved signup policies and current public versions. Clear WI007 draft fields and retention exceptions. Require matching Toss TEST merchant and keys, billing encryption and callback URLs, official endpoints, authenticated smtp, external delivery, billing dispatch and scheduled jobs. Check authorized recipients, limits and queues before enabling egress. Startup requires scheduled jobs, so isolate upstream effects independently even during a smoke test.
5. One writer only. B2TrialWorkGate.java:38 and B2TrialExclusions.java require app.b2.trial-ledger, an absolute canonical protected regular file outside media and rollback roots. Independently preserve the latest head and provenance. Verify against b2_trial_control and reconcile stale, closed or missing histories offline. Rehearse an operator entry point for enrollment, closure and recovery before admission. Internal services and test fixtures do not install these operations.
6. B2PilotEnrollment.java:37–80 requires independent issuance and same-day KST snapshots for exactly 30 distinct verified individual users and nonrenewing grants, one active plan, 2026-11-23 through 12-22 inclusive, five per day and unchanged usage. Stop on payments, pending changes, drift or date rollover. No automatic discovery, grant extension or replacement. Reconcile seal and database commit before proceeding.
7. scripts/deployment/b2_nginx.py SHA-256 5fac4ef7993f945fc9c0ad0f53c54dd1a514a8491ddd63e23bed5e139d3518a0. Compare all three private input pins, preserve aliases, certificate checks, evidence links and upstream. Root is /opt/atstudio/releases/20261212-b2-test/frontend. Lines 38–63 accept the original probe and seven dated receipts only. Review successor routing and pins together, keep old paths protected, test the complete private candidate with nginx -t. Synthetic renders must never be installed.

## Smoke tests and rollback

Before public routing repeat WI014 desktop/mobile monthly and annual journeys under isolated authority. Check TLS and deep links, anonymous range 206, private path denial, old evidence and receipt access controls, registration and verification, restricted stale session, consent and optional opt-out, pilot quota and expiry, own-only downloads, TEST license, no external channel forwarding, admin catalog and protected data counts. Separate permission is needed for actual sends and provider tests. Verify withdrawal, closure, blocked queues and replay in synthetic isolation. Require zero unresolved payment attempts, pending file cleanup and trial carryover before formal sales.

On mismatch stop admission, traffic and outbound work. Before any new writes or seal, retain the prior matched release and verify monitoring and protected assets. For partial DDL, isolate and reconcile actual state first. After sealing or admission, preserve the newest ledger, pending work and records. Never expose trial identities via an older unrestricted build, substitute an empty ledger, reenroll a pre-seal copy, retry an uncertain charge or restore deleted data to service. Reconcile offline with trusted mappings and replay exclusions, verify the head, protected data and negative access tests, then seek authority for reopening. Local rollback means withholding this ignored pair.
