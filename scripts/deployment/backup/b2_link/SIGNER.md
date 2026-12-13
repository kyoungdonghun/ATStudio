# Independent B2 signer bridge

WI-20261213-ATS-001 covers a local synthetic exercise only. No service,
scheduler, key enrollment, flag or network connection is provided here.

## Process contract

A trusted caller on the independent Linux side starts a fresh root process
with isolated Python, no site, no bytecode and no optimization
(`/usr/bin/python3 -I -S -B signer_bridge.py`). The caller must independently
pin the interpreter and adapter, use a sanitized environment, use private
pipes and bound the process lifetime. Send exactly one ASCII ISO date plus
LF and close stdin. Pass no arguments, key, mirror, reference or path.

Accept only a clean exit 0, empty stderr and one complete binary frame.
The bytes are canonical WI047 JSON, one LF, and exactly 64 raw signature
bytes. Split once at the first LF. Never strip or log binary bytes. Any
other outcome, including a timeout, is a hold. Preserve the original state
and reconcile any consumption before further action. A lost response does
not permit reissuance.

## Independent custody

The adapter requires the unchanged WI047/03 b2-witness.zip under
`/usr/local/lib/atstudio-evening-witness/`. It checks the root-owned
path, size and fixed digest before importing from the ZIP. The existing
WI047 root at `/var/lib/atstudio-evening-witness/` holds policy.json,
latest.ledger, archive/initial.ledger, prior daily ledgers, out/, the
private key and witness.pem under the original custody checks.

A separate authority must supply the current daily approval at
`/etc/atstudio/b2-witness-heads/YYYY-MM-DD.json`. The directory and file
are root private. The file uses WI047 compact, sorted JSON with no newline.

| Field | Meaning |
| --- | --- |
| day | Requested KST date in ISO form |
| policy_sha256 | SHA-256 of the exact approved policy bytes |
| ledger_sha256 | SHA-256 of the exact approved mirror bytes |
| erasure_head | Last hash from the verified exclusion chain, 64 zeros for the empty chain |

This component never generates or refreshes the approval. The authority
must verify freshness outside the signing host and keep approvals and
mirror stable throughout issuance. Use one trusted writer, quiesce
updates during issuance and retain an independent history. Matching a
dated approval cannot detect a stale authority or coordinated rollback
of all state. Production independence, time synchronization, private
transport and custody remain unverified.

## Execution limits

The signer enforces seven days, 22:51 inclusive to 23:00 exclusive KST,
a distinct machine identity and the original Ed25519 and history checks.
The daily archive is the exclusive claim. Partial output or archive state
blocks another attempt. The adapter checks policy and mirror before and
after, then releases only a matching verified signed prefix. No backup
job, mirror writer or recovery action runs here.

WI-20261213-ATS-004 binds each WI047 issuance clock sample to the
requested date and requires it to be at least the bridge start time.
The one-shot bridge temporarily wraps the signer's Python clock reference
and restores it even on failure. The signed ZIP and system clock remain
unchanged. Do not share the signer module between concurrent callers.
A clock failure after an exclusive claim still consumes that attempt.

For a synthetic Windows test run this suite alone in a clean interpreter.
It uses temporary keys, the exact ZIP, fixed local OpenSSL and simulated
POSIX path checks and time. See the WI evidence for the separate Ubuntu
guest run and its scope.

```powershell
python -I -S -B -m unittest discover -s scripts/deployment/backup/b2_link -p test_signer_bridge.py -v
```
