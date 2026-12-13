# B2 evening link

This is a set of one-shot adapters for a protected caller. No task, service,
network route, secret, key enrollment or deployment is configured by import.
See [signer](SIGNER.md), [transport](TRANSPORT.md), [PC custody](../b2_evening_pc/README.md)
and [review evidence](../../../../deliverables/agent/WI-20261213-ATS-005-evidence-pack.md).

## Caller contract

Use fresh isolated Python 3.14 on Windows with no site imports or bytecode
writes. Pin the launcher, interpreter, PC runner and read-only dependency
tree separately. Import pc_runner first. Its bootstrap checks the WI046
archive and its source manifest. Delivery checks the WI004 secure_link.py
digest and location. The child executable and exact argv have independent
SHA-256 inputs. Compute command_pin over backup_protocol.encoded(command)
at approval time using the full tuple of strings including the absolute
executable path. Preserve the approved value separately. Freeze scripts,
environment, working directory, dependent binaries and channel endpoints
outside that tuple as well. Supply no shell, switchable target or secret
on the command line. Use a dedicated child that owns its pipes, exits
promptly and leaves no descendants.

Supply a private local directory named b2-evening-monitor-YYYYMMDD, one
writer, approved KST first date, REQ/WI, repository, machine and PEM pins,
fresh 32-byte receipt key and policy-specific 43-character HTTP password.
Check ACLs and external journal continuity before every invocation. Local
checks cannot detect complete rollback. Only a separately approved initial
provisioning may call runner.enroll() once on an empty directory. Preserve
partial state on failure. Routine operations open SQLite in mode=rw.
WI005 binds the local monitor tag to the full approved policy, including
repository, machine, approval and PEM pins. A WI003 tag cannot pass this
check. Preserve existing journals and hold on a mismatch. No automatic
migration or re-enrollment is available. Wire receipt authentication and
the historical WI046 ZIP are unchanged.

```python
from pc_runner import Policy, Runner
from secure_link import client_context

policy = Policy(first, approval_reference, repository, machine_pin, pem_pin)
runner = Runner(policy, folder, receipt_key, password)
# 22:51 KST only, once per scheduled date
ctx = client_context(client_cert, client_key, server_cert, server_der_pin)
result = runner.deliver(day, ctx, command=command, exe_pin=exe_pin,
                        command_pin=command_pin, public=public_pem)
```

The independent signing environment must already be running. A cold guest
boot can take minutes. The local executable must securely reach the authorized
Linux process within the 30-second child deadline. The signer transport,
authentication and custody are external prerequisites. The local exercise
uses a synthetic child only. The runner reads a bounded frame, checks empty
stderr, exit status and the pinned Ed25519 public key through local OpenSSL.
The signed pair then uses the separate mTLS channel. Its loopback receiver
still needs protected ingress. Stop on any hold. Never issue or deposit
again to resolve uncertainty. runner.compare(day, ctx) reads back an existing
commitment and preserves DELIVERY_UNCERTAIN even on a match.

## Observation

At 23:35 KST and eligible later checks, construct the same runner and call
`events, report = runner.poll()` independently of the signing channel.
WI046 handles late logon, hourly retries up to eight polls per day and
authenticated receipt persistence. By default errors create LOCAL_ONLY
claims. A separately authorized caller may supply submit=AlertRoute(...)
from pc_runner with a month-specific authority and bounded sender. A lost
reply consumes the claim. Reconcile alerts independently. Check originals
using the enrolled policy and a synchronized clock. Keep the alert route
and runner on the same KST date. The runner rechecks time during
authorization and rejects backward movement between its samples. Compare
with runner.verify_received(day, original_bytes). Seven verified receipts,
no holds and reconciliation with storage and release evidence are required.
Terminality alone does not establish success or restoration.

## Local reproduction

Run from the repository root in separate interpreters for each role.
WI005 uses temporary keys, ephemeral loopback TLS, in-memory receipt TLS,
simulated clocks and mock storage. No persistent task or external send.

```powershell
python -I -S -B scripts/deployment/backup/b2_link/test_pc_runner.py -v
```
