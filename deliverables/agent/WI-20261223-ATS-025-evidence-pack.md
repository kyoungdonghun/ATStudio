# Evidence Pack · WI-20261223-ATS-025

## Summary

On December 23, 2026 KST, re started the local pricing JAR against a verified replacement MySQL instance, exercised owner and role checks, induced a failed health check and returned to the original instance for public reads. A separate sealed fixture tested two JAR versions. [Handoff](WI-20261223-ATS-025-handoff.md) · [Summary](../user/WI-20261223-ATS-025-summary.md)

## Scope and DoD

- [x] Compare all recovered business and control tables, files, pending marker, recorded rights and original source state.
- [x] Keep the existing foreign UUID refusal. Require a new proof after full local validation before starting the replacement.
- [x] Exercise ownership, rejection, persisted session drift, fail-closed behavior and controlled return to the original instance.
- [x] Test older package compatibility on a separate synthetic read-only database. Leave business writes and deployment unapproved.

## Reference documents

The handoff supplied the following pointers under `.claude/config/context-injection-rules.json` for role `re`, reliability testing, required tiers [0]. The ATS tag comes from `.claude/config/workspace.json`.

| Tier | Documents | Purpose |
| --- | --- | --- |
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` | Scope, testing and reporting |
| 1 | `docs/policies/{security-policy,quality-gates}.md`, `docs/architecture/system-design.md` | Isolation and evidence |
| 2 | `docs/index.md#current-decision-entry`, [REQ003](../user/REQ-20261223-ATS-003.md), [REQ031](../user/REQ-20261220-ATS-031.md), [WI121](../user/WI-20261220-ATS-121-summary.md) | Approval and remaining work for ⑯ |
| 2 | [WI004](WI-20261223-ATS-004-evidence-pack.md), [WI011](WI-20261223-ATS-011-evidence-pack.md), [WI014](WI-20261223-ATS-014-evidence-pack.md), [control restore](../../scripts/validation/sales_control_restore.py) | Previous restore refusals, comparison logic and JAR pins |
| 2 conditional | `.agents/skills/react-best-practices/AGENTS.md`, `docs/standards/frontend-standards.md` | No React work |

## Evidence pointers

Three new scripts and the two reports linked above belong to WI025. Existing deployment, launch, application and migration helpers were unchanged. The local checkout was main at `7fec0b9010a6520ed86d68837b3e370bb53c867a` with pre-existing changes. No Git write. The JAR came from the verified WI014 snapshot, independently hashed on this machine. No claim that it was built from the current HEAD.

1. [Fixture](../../scripts/validation/sales_replacement.py#L28) uses [disposable loopback MySQL children](../../scripts/sales_migration/rehearse.py#L32), temporary credentials and generated media. [A synthetic period](../../scripts/validation/sales_candidate_loopback.py#L19) and a directly seeded license, entitlement, download and recording exercise reads. A separate pending order retains the next ID of 7111. These are persistence fixtures. No provider or economic settlement was simulated by a real transaction.
2. [Capture and restore](../../scripts/validation/sales_replacement.py#L242) require different data directories, ports and UUIDs. Two quiescent logical dumps, four files and two original proof files are compared by path and hash. [WI004](../../scripts/validation/sales_control_restore.py#L119) checks 62 sales tables and the launch table including effective DDL, row hashes and generators. Its Python gate rejects the original proof on the second server. No JVM was started to test an invalid pre-launch proof. A damaged private attachment also stopped issuance before a reservation. Only that disposable copy was repaired from the verified capture.
3. [Issuance](../../scripts/validation/sales_replacement.py#L114) is part of a no-argument local drill. A separate activation directory retains its one-use reservation. The digest covers the release, JAR pin, old and new UUIDs, prior digest, eight capture hashes and a random nonce. The transaction updates only the disposable replacement's launch record, conditioned on exact prior values, the new server identity and one affected row. Before a completion receipt, [validation](../../scripts/validation/sales_replacement.py#L282) compares both schemas, all sales rows, generators, original state, media and rights again, then the checker reads back the launch row. Neither server accepts the other's proof. Original files and SQL dumps remain untouched.
4. [Application checks](../../scripts/validation/sales_replacement.py#L167) use the existing [bounded launcher](../../scripts/validation/sales_read_restart.py#L65), matching loopback PID, release header and body bounds. No provider or mail server was listening on the reserved destinations. The temporary replacement account has SELECT and UPDATE on users for login and logout. All three synthetic actors logged in and out. The owner read license 1 with exact dates, terms, scope, ISRC, generation, source digest and download history. The other account saw no licenses and the exact 404 denial. The admin catalog returned 403 to a member and the six reviewed plans to the administrator.
5. [Return gate](../../scripts/validation/sales_replacement.py#L311) held during a persisted login change. After logout, the target matched all sales rows except the automatically updated `users.updated_at` field, including restored NULL refresh hashes. The final version compared the target to the original directly. It also checked control identity, definitions, generators and files. Moving the receipt to a held path caused an empty HTTP 503 from the running application. The harness stopped that child, locked its database account, checked the state again and disposed of the replacement. The original instance then served three public reads with SELECT only. Both applications returned the single demo track, six plans and bytes 2300–2650 of the exact MP3. Final source checks included the closed-source row digest, generators and files, plus the original sales and launch snapshots, proof and capture. Temporary system accounts and server metadata are outside the business data comparison.
6. [Archive compatibility](../../scripts/validation/sales_replacement_archive.py#L29) used another fresh child, its own proof, invalid password hashes on all three users, no refresh hashes, SELECT only and both MySQL read-only flags enabled until disposal. The current and earlier JARs share a release label. Separate literal digests identify them. Each served exactly three public GETs on the same fixture. Full sales and launch state matched between boots and after the old JAR stopped. The earlier version predates current registration checks. This test authorizes no older write flow.

## Commands and outputs

Windows, Python 3.14.3, JDK 17.0.12, MySQL Community Server 8.0.45, the existing local FFmpeg and cached BCrypt dependencies. Run from the repository root with 18083 idle and no parallel user of the pricing listener. Neither script accepts operator arguments. Console observations are summarized below. Child logs and fixture secrets were confined to temporary directories.

~~~powershell
Get-FileHash build/wi20261223-014-final/*.jar,build/wi135-final/*.jar
Get-Date -Format o
python -B -u scripts/validation/sales_replacement.py
if ($LASTEXITCODE) { exit $LASTEXITCODE }
Get-Date -Format o
python -B -u scripts/validation/sales_replacement_archive.py
if ($LASTEXITCODE) { exit $LASTEXITCODE }
Get-Date -Format o
foreach ($case in 'test_sales_replacement.py','test_sales_control_restore.py','test_sales_read_restart.py','test_sales_roundtrip.py') {
    python -B -m unittest discover -s scripts/validation -p $case
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
}
~~~

| Run on December 23 KST | Result | Listener seconds in order | Total seconds |
| --- | --- | --- | --- |
| 17:26:19–17:27:53, initial replacement and return | PASS CLEAN | 21.389, 19.592 | 93.460 |
| 17:28:42–17:29:52, sealed current then WI135 | PASS CLEAN | 22.910, 22.345 | 68.431 |
| 17:30:10–17:31:40, final replacement and return | PASS CLEAN | 16.596, 17.459 | 88.802 |

The archive run imported the initial shared helper. Subsequent changes added the explicit system temporary parent check, tightened identity and commit checks, compared rollback rows to the source, checked rollback schema and control identity, and strengthened integer assertions. The final replacement run exercised those changes. The archive script was unchanged. The independent review can repeat both on the final helper. Timings include setup and disposal in the total. Listener times do not measure full traffic recovery.

## Tests and failures

The first run of [13 new offline tests](../../scripts/validation/test_sales_replacement.py) passed 12. The reservation substitution test incorrectly sourced mock database readback from the modified file, causing an earlier control readback hold. [The mock](../../scripts/validation/test_sales_replacement.py#L25) now retains the digest seen during the transaction. The isolated test passed using `python -B scripts/validation/test_sales_replacement.py Admission.test_post_commit_reservation_replacement_holds_receipt -v`. The final suite passed 13/13 plus 6/6 restore, 10/10 restart and 6/6 roundtrip, totaling 35. Controls include unknown commit without replay, absent receipt after drift, wrong server or release, wrong rights, rollback refusal on new rows, DDL, generator or file differences and wrong or writable archive state. Initial read-only source lookups used incorrect migration and recording-controller directories and were corrected with file searches. No failed database or JVM trial.

| Artifact | SHA-256 |
| --- | --- |
| WI014 pricing JAR | `74b12337b6163f620f2c291d2466ad38bfb017772eeb907258a9e1313a2e2c62` |
| WI135 archive JAR | `6b8968b1b30ceab3e9501d18f397dbced2ff259a6967a0377d5b761310a36c0a` |
| Final `sales_replacement.py` | `cedef2f4449dff161b101ec974ad0d826ef401e60e7ea4fe71e9d5141a5a1109` |
| `sales_replacement_archive.py` | `7020404b3a4f46387d6c4022946853c5359b7defb29cd4f743335c71c02bd087` |
| `test_sales_replacement.py` | `e09a4073b1e1ba5163412294a54e66a622ccd4a56130f55c38904f248e23b663` |

## Risks, rollback and follow-up

- Exclusive local test fixtures only. No external server, backup repository, real keys, schedule, funds, commercial access, provider, real data, live migration or deployment. The launch claim is a synthetic in-process decision. It cannot authorize an operational replacement.
- This drill intentionally fails health by withdrawing a receipt. It does not simulate host loss, DNS or proxy traffic changes, replication lag, or reconciliation of concurrent purchases. A changed business state must hold return until reconciled independently. Actual key recovery, separate-host recovery, safe writes and recovery objectives remain open.
- The harness uses retained child handles and temporary fixture contexts. A failed check stops progress and does not replay an uncertain claim. To retire the rehearsal, remove only the three new validation files, preserving this record and historical WIs. No runtime, scheduling or business-data reversal is required.
- Independent E review under REQ003 follows WI025. Keep the two integration scripts serial because they share port 18083.
