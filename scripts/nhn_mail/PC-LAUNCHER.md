# PC15 NHN launcher candidate

**External execution and real disposal are closed.** The Windows launcher has no trusted measurement for the single trial and no trusted approval digest for the earlier route. It stops before private reads, database creation, ports or submissions. Only offline tests exercise the candidate paths. The earlier SENS approval and December 23 JAR remain unchanged. Historical fingerprints cannot authorize these bytes.

The [independent review](../../deliverables/agent/WI-20261225-ATS-027-evidence-pack.md) extends the [direct confirmation exercise](../../deliverables/agent/WI-20261225-ATS-024-evidence-pack.md) and retains the [previous ledger path](../../deliverables/agent/WI-20261225-ATS-019-evidence-pack.md) for regression coverage. The [B2 pilot restrictions](../../docs/current-operations.md) and backup arrangements remain intact. First and repeat original downloads, commercial sales and Toss LIVE remain closed.

## Local checks

From the repository root use an isolated Python 3.14 interpreter on Windows. A fingerprint is a measurement only. The external switch currently prints `PC15 NHN HOLD` and exits 2. Never use that switch as a probe after an activation change.

~~~powershell
$env:ATS_PC15_LOCAL_SYNTHETIC = '0'
python -I -S -B scripts/nhn_mail/pc_launcher.py --fingerprint
python -I -S -B scripts/nhn_mail/test_pc_approval.py -v
python -I -S -B scripts/nhn_mail/test_pc_once.py -v
python -I -S -B scripts/nhn_mail/test_pc_disposition.py -v
python -I -S -B scripts/nhn_mail/test_pc_launcher.py -v
~~~

For the four optional integration tests use the local JDK 17, MySQL 8.0, Node, Chrome and a preinstalled Playwright Core module. Use a dedicated PowerShell session. Reserve loopback ports 19125, 19412 and 19413. Do not run another PC trial in parallel.

~~~powershell
$env:PLAYWRIGHT_MODULE = Join-Path $env:LOCALAPPDATA 'npm-cache/_npx/e41f203b7505f1fb/node_modules/playwright-core'
$env:ATS_PC15_LOCAL_SYNTHETIC = '1'
try {
    python -I -S -B scripts/nhn_mail/test_pc_launcher.py -v
    if ($LASTEXITCODE) { throw 'Offline launcher checks failed' }
} finally {
    $env:ATS_PC15_LOCAL_SYNTHETIC = '0'
}
~~~

The opt-in invocation repeats the launcher unit tests and adds four integration cases. Count each case once. Each uses its own temporary directory, which the test harness removes after checking the final state.

- **Standalone JAR.** Start the actual candidate with inert keys and a protected two-unit claim. Check capabilities, preservation of the original claim and empty order, agreement, token and notice tables.
- **Direct confirmation in Chrome and MySQL.** Feed synthetic answers to `once_operator` and exercise the shared session, including enrollment assembly and cleanup of the in-memory merchant dictionary. Check the original claim and retained state without a monthly ledger or approval and credential files. Verify that repeating the comparison response cannot authorize disposal. Confirm disposal separately, then verify the same claim survives and a fresh session cannot start.
- **Direct confirmation with a lost receipt response.** Discard the Java worker's reply after the simulated receipt submission. Verify one committed synthetic payment, one active entitlement, an unknown notice and no acceptance marker for the receipt. Check that the operator cannot restart, mark a match or request disposal confirmation. Compare snapshots of the retained files before and after those checks.
- **Earlier Chrome and MySQL route.** Exercise the same checkout with a synthetic enrollment and isolated monthly SQLite ledger. Check retained state, simulate separate confirmation, remove disposable trial records and two inert CurrentUser DPAPI copies, then check replay refusal.

All Chrome cases use the candidate classes through SalesPcRehearsal, simulated Toss and the offline Java exchange. The two direct cases substitute a review value, terminal, provisioning, merchant lookup, child supervision and browser participant. They use an offline address that skips the external routing checks. Separate tests exercise routing, protected approval and provisioning with synthetic records. The launcher unit fixtures mock owner checks. The dedicated approval suite and Chrome cases also exercise real Windows ACLs. No test establishes external acceptance, actual inbox receipt or participant consent.

The aggregate includes pc_once.py, pc_approval.py, pc_disposition.py and the launcher test script and checks the individual digests of the Java rehearsal, OfflineBridge, TrialExchange and trial_faults.py. Each Chrome exercise substitutes TrialExchange only inside its own test. The independent counter must show one verification POST and one receipt POST in order. The older OfflineBridge returns the same identity for both responses, so it cannot establish two distinct submissions. Never edit or repin that fixture for this test.

## Reproducing the pair

The [WI005 build record](../../deliverables/agent/WI-20261225-ATS-005-evidence-pack.md) and [WI006 checks](../../deliverables/agent/WI-20261225-ATS-006-evidence-pack.md) identify the corrected JAR. The local staging root is `build/WI-20261225-ATS-008`. Keep this ignored artifact outside the historical sales-pc-java directory.

To reproduce in a fresh staging root, export the following sources from the reviewed commit into that directory. Use an empty destination and stop on any error. No temp tree is needed. Gradle and frontend packages must already be available locally.

~~~powershell
$stage = 'build/WI-20261225-ATS-008'
if (Test-Path -LiteralPath $stage) { throw 'Preserve existing staging directory' }
New-Item -ItemType Directory -Path $stage
git archive --format=zip --output="$stage/source.zip" afb433e34ebea67ddfdf62ff10001be7868d4d8e build.gradle settings.gradle gradle gradlew.bat src
if ($LASTEXITCODE) { throw 'Source export failed' }
Expand-Archive -LiteralPath "$stage/source.zip" -DestinationPath $stage
Push-Location $stage
try {
    $env:ATS_SALES_RELEASE_ID = 'ats-pc-15-20261220'
    .\gradlew.bat --offline --no-daemon --max-workers=2 -PsalesRelease=true --console=plain prepareSalesRelease
    if ($LASTEXITCODE) { throw 'PC build failed' }
} finally { Pop-Location }
python -I -S -B scripts/nhn_mail/pc_launcher.py --fingerprint
~~~

The launcher expects the staged `build/sales-pc-java/libs/ATStudio-0.0.1-SNAPSHOT-sales-release.jar` at SHA-256 `54bb69d5a4046e73866f8fef63b98394c7851bdae4ce39eedef0011ab78cf14b`. In the repository root retain the four [worker JARs](README.md), the PC release marker and four [pinned frontend assets](../validation/sales_pc/edge.py). If missing, build the worker using its offline instructions and the frontend using `node_modules\.bin\vite.cmd build --mode sales-pc-test` in a clean frontend checkout of the same commit. Do not overwrite other artifacts. Reconcile any difference before proceeding. Review the aggregate fingerprint independently, including the launcher, helpers, SQL, Java executable, web and worker bytes. It does not attest to the operating system, JDK libraries, Python installation, database tools or runtime state.

## Direct confirmation for a single trial

This is the review sequence for a future authorized run. Both `--once` and `--dispose-once` are disabled. No real commands, inputs or console checks are needed for the local exercise.

The public code review pin `scripts/nhn_mail/reviewed.sha256` is absent. Both actions require an independently reviewed match to the current aggregate. The file contains no transaction approval and its contents alone cannot authenticate who reviewed the code. Never copy a local measurement into that file to enable a run. Keep the exact reviewed set intact through any subsequent disposition.

1. Independently review the final measured bytes, interpreter, dependencies, machine, designated routing pins, storage and retention. The person responsible for the NHN console must verify the correct sender and project, actual usage, pending activity, free balance for two messages and zero incremental KRW. Suspend competing sends. The launcher cannot establish these facts, reserve provider quota or reconcile delayed billing.
2. Confirm the current KST date, `SEND 2 FREE` and `TEST 9900 ONCE`. This covers one consenting designated adult, one individual STANDARD monthly KRW 9,900 TEST purchase and one verification and one receipt to that person's inbox. No renewal, general signup, original delivery or LIVE operation.
3. The reviewed flow would prompt privately for the designated inbox, NHN project credentials and the two existing Toss TEST keys. Keep these out of command lines, chat and reports. No separate approval or credential copies or monthly SQLite ledger are needed. Stop on conflicting prior records, including the current month's SQLite journal, WAL or shared-memory files, and preserve them.
4. The run directory is single-use. The local protected `nhn.once` claim records only the day, release, measured fingerprint and two units. After consumption, a timeout, mismatch, lost reply or interruption requires preserving the remaining records for reconciliation. Do not rerun, clear the claim, switch directories or fall back to the earlier route.

## Earlier approval and ledger path

The following requirements apply only to the disabled `--run` route. Do not prepare these files for the direct trial.

1. Independently review the final code and the exact staged pair, trusted interpreter and dependencies, local accounts, ports, storage and retention. Confirm the participant is the designated consenting adult and explicitly authorize one individual STANDARD monthly KRW 9,900 TEST purchase, one issuance, one approval and two messages to one inbox. No renewal, original delivery, general signup or LIVE operation.
2. A future independent review must establish a trusted source for the SHA-256 digest of the sealed approval. The current trusted_digest() always returns None. There is no CLI or environment override. Keep the future non-executable pin outside the measured set and authenticate its origin independently. Finalize and measure the reviewed code before issuing the approval that references it. Never trust a digest computed from the presented approval as its own authority.
3. [The reader](pc_approval.py) checks CurrentUser DPAPI copies nhn-pc15-approval.dpapi and nhn-pc15-credentials.dpapi in the original private directory. Keep both copies exclusive to this trial. The approval binds the release, measured set, KST date, scope, recipient and merchant pins, route, protected credential bytes, reconciled allocation and ledger identity. It requires affirmative sender, billing, usage, history and disposition checks and zero incremental KRW. Independently verify those assertions. Provider usage must equal outside consumption plus all recorded route spending. Remaining free units must cover the entire unused monthly ceiling, including both TRIAL units. Never create a fixture ledger or import SENS allocations for external use.
4. After interactive confirmation the provisioner rechecks the approval and unused nhn-trial-YYYY-MM.sqlite ledger. The original file identity, digest, schema, integrity and allocation must agree, with no SQLite sidecars. The reader rechecks the KST date after validation and before returning credentials. Both TEST merchant pins must match before reservation. The operator claims two units in one event. Later reviews require that exact event and the consumed marker without provisioning again. The gateway checks the accepted verification and the exact used token for the designated account before each billing transition. A match requires one consistent order, both protected acceptances and participant confirmation of inbox receipt.
5. Preserve consumed state and remaining records on any uncertainty, including timeout, disagreement or a lost reply. No provider lookup, automatic retry, automatic disposal or schedule is included. Reconcile manually under separate authorization. Do not rerun, clear claims, change directories or release the reservation.

## Timing and final disposition

The launcher revalidates the consumed trial, recipient, day and measured files before copying the JAR and before child startup. The participant window closes on return, interruption, 30 minutes or KST midnight, whichever comes first. A write already admitted may finish. Preserve and reconcile its result.

- **Signup and billing.** The gateway allows one signup submission and requires the app's HTTP 201 response for the designated individual account before forwarding billing. After reading the body and checking the app on the upstream socket, the gateway repeats the approval check. Less than 10 seconds may elapse from gateway dispatch to forwarding, leaving the 100-second upstream timeout inside the 110-second client budget. This excludes time before dispatch and cannot guarantee a timely browser response. Billing also needs accepted verification and more than 110 seconds before KST midnight.
- **Both mail submissions.** After each message is claimed, the relay rechecks the consumed approval before submitting, including the receipt after payment. The 45-second SMTP allowance includes 20 seconds to start, 20 seconds for the worker and five seconds of margin. Revalidation consumes the original start window. Expiry leaves the claim in place.

Both protected attempts and their grouping keys must be distinct. An identical request ID requires two present, different sequence numbers. Recheck the same records around participant confirmation. The last console acknowledgement can still wait after the gateway, application and SMTP stop. Keep the operator present until MySQL has stopped.

`MATCHED · RETAINED FOR REVIEW` means the comparison succeeded, MySQL stopped, the same-day checks passed again and a protected comparison record was written under the original lock. Status remains `CONSUMED_REVIEW_REQUIRED`. Both modes bind the stopped database and mail evidence. The direct trial seals the original claim including file identity and digest under `pc15-nhn-once-v1`. The earlier v2 seal binds both trial copies and the consumed ledger's allocation, file identity and digest. The seals are not interchangeable. Preserve earlier evidence without converting or recreating it.

[The disposition module](pc_disposition.py) checks the sealed evidence and original two-unit claim under lock before and after a separate `DISPOSE PC15 MATCHED` confirmation. Before any real use, separately authorize the operator, confirm retention obligations and participant notice, and establish a reviewed confirmation channel. A later review uses the original claim or ledger month without renewing the approval or reserving again.

The operation removes the stopped trial database, trial mail records, match marker and comparison record. Only the earlier route removes two trial-only protected copies. After database removal, it rechecks the remaining files against the original comparison, including all mail evidence and any trial-only copies, before further removal. It rechecks the claim again before retiring the comparison record and marking completion.

The anonymous summary, completion marker, consumed marker and lock remain alongside the original routing pins and either the unchanged protected `nhn.once` claim or the earlier ledger. Cleanup never permits another run. An interruption can leave partial removal. Preserve every remaining record, including any `disposing` marker, and reconcile without retry. Local removal makes no claim about provider records, backups or physical erasure.
