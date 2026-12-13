# Unarmed evening backup artifacts

## WI047 review candidate

The [independently reviewed local candidate](../../../../deliverables/agent/WI-20261212-ATS-047-evidence-pack.md)
is under `build/WI-20261212-ATS-047/03`. Retain the originals and the two
earlier review attempts as evidence. Use the matching worker, signer and
preflight from `03` together. The original reproduction commands below
remain specific to WI041.

```powershell
$lab = 'scripts/deployment/backup/b2_evening'
python -I -S -B "$lab/review.py"
python -I -S -B "$lab/review.py" --check
python -I -S -B "$lab/test_review.py"
```

Use the existing pinned Windows OpenSSL and Python. The tests use disposable
synthetic keys and clocks. Keep the WI041 inputs and their original builders
available. A pre-existing conflicting file stops the build.

- Use a separately authenticated approval. WI047 excludes requests and WIs
  dated through December 12, 2026, the preparation date. Both identifiers
  need valid ordered dates and nonzero ASCII numbers. The worker also checks
  the issue date. These checks cannot establish actual human approval.
- The signer checks its clock at issuance and after the final OpenSSL check.
  On any hold, retain the archive and all partial files for reconciliation.
  Deliver a pair only after positive completion and separate validation.
- From admission through receipt publication the worker retains the guard and
  shared operations locks. It authorizes replacement of the four proof
  descriptors while preserving the rest of the commissioned configuration.
- Both the KST launch minute and elapsed time below 60 seconds are required
  through the call to capture. The later freeze still needs at least 1,650
  seconds of remaining budget. The capture and publication deadlines below
  are unchanged. An unarmed guest check cannot establish these time budgets
  on a real host.

## WI041 baseline

WI041 derives a seven-day worker and a separate signing package from
[WI036](../b2_cutover/README.md) and the [independent signer](../b2_native/b2_witness.py).
The immutable inputs and outputs are identified in the
[evidence pack](../../../../deliverables/agent/WI-20261212-ATS-041-evidence-pack.md).
No keys, arm, commissioned configuration, deployment or activation are supplied.

## Local reproduction

Use repository-root Windows Python with the existing OpenSSL executable for
the synthetic signing test. The builder refuses different existing bytes.

```powershell
python -I -S -B scripts/deployment/backup/b2_evening/package.py
python -I -S -B scripts/deployment/backup/b2_evening/package.py --check
python -I -S -B scripts/deployment/backup/b2_evening/test_evening.py
```

The output directory is `build/WI-20261212-ATS-041`. Its three reference
files follow. Preserve the original ZIPs, policy files and records.

| File | Role |
| --- | --- |
| b2-daily.zip | Unarmed worker for the established B2 Linux paths. Contains only the public verification logic. |
| b2-witness.zip | Independent signer. Keep this ZIP and all signing material off the source server. |
| evening_host_check.py | Read-only WI037 derivative pinned to this worker. The earlier host_check.py is superseded. |

## Commissioning differences

Require an independent decision for a specific first date, source, cost,
custody and recovery plan. Retain all [native prerequisites](../b2_native/README.md)
and [cutover evidence](../b2_cutover/README.md), including 14 independently
reviewed historical IDs plus the verified final one-shot B1 record. Use new
keys, dedicated ledgers and fresh authority. Never activate two workers on
the shared B2 paths. Preserve all interrupted work for reconciliation.

- The policy ID and spool directory are `ats-b2e-YYYYMMDD` using the first
  KST date. The probe is `ATSMON2 ats-b2e-YYYYMMDD` followed by LF. Preserve
  previous namespaces. Align the proxy, Windows enrollment and signed dates
  with this new ID. Use a new HMAC key for PC receipts, separate from the
  Ed25519 signing key.
- The operation is `B2_SEVEN_EVENING_CAPTURES` and the arm subject is
  `ARM_B2_EVENING`. This REQ and WI cannot serve as operating authority.
  Issue the approved policy before the first capture, with the final expiry
  exactly at 23:30 on the seventh date. Existing attempt, budget, no-catch-up,
  source, witness and restore checks still apply.
- Protect the independent signer's `/var/lib/atstudio-evening-witness`
  directory and verify the separate ZIP and full custody manifest externally.
  Its canonical policy has the original seven fields plus `policy_id`.
  Only use the independently maintained, verified exclusion ledger.
  The signed payload binds both the policy ID and the pinned public-key hash
  along with the original source, repository, approval, ledger, date and time.
  Deliver only the dated JSON and 64-byte detached signature to the worker.
  The same calendar day, valid ledger prefix and fresh signature are required.
- For the rehearsal preflight, retain the original 02:00–04:00 protection.
  Also avoid 22:51 through 23:35, including the 95-minute lead time. A missing
  archive, unknown service state or unavailable tool still blocks readiness.

| KST, seven authorized dates | Action |
| --- | --- |
| 22:51 inclusive until 23:00 exclusive | Issue a same-day independent signature and check delivery before capture |
| 23:00 to before 23:01 | Enter once and finish the bounded launch checks |
| Before 23:29 | Complete the online capture |
| Through 23:30 | Publish the immutable signed PC packet |
| From 23:35 | Separate PC check under WI042 |

Rehearse isolation, signer custody, secure delivery, drift, clocks, resource
limits, failure alerts and restore independently before any operational use.
The checks do not measure actual provider cost or guarantee PC uptime.
