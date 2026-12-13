# Synthetic B1 to B2 evening handoff

[WI048 evidence](../../../../deliverables/agent/WI-20261212-ATS-048-evidence-pack.md) · [REQ010](../../../../deliverables/user/REQ-20261212-ATS-010.md)

Use the reviewed Windows checkout with Python 3.14.3, pinned Git OpenSSL and the WI045, WI046 and WI047 revision 03 files. From the repository root run the standalone test program so the parent and children both install their audit guards.

```powershell
$out = 'build/WI-20261212-ATS-048'
if (-not (Test-Path -LiteralPath $out)) { New-Item -ItemType Directory -Path $out }
python -I -S -B scripts/deployment/backup/b2_evening_integration/test_bridge.py
```

The program works inside disposable subdirectories of WI048. It verifies archive digests and manifests, runs the synthetic B1 entry, transfers seven independently generated Ed25519 pairs through the PC library and runs the worker with simulated clocks, source inputs and storage. It uses the worker's own published receipts. The Windows PC reader sends HTTP requests through Python TLS memory BIOs without opening sockets. A temporary certificate is trusted only inside the test client's context. There is no system trust change, schedule, deployment or mail.

The synthetic first date is December 13, 2026 KST. The signer and worker use separate interpreter processes within one temporary Windows fixture. Separate processes do not establish independent operational custody. This test cannot certify real isolation, source freshness, resource limits, actual proxy or provider behavior, backups or restores.
