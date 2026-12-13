# WI-20261213-ATS-069 · Verified host inputs, isolated media and readiness

2026-12-13 KST · se · Local Windows synthetic checks. [Handoff](WI-20261213-ATS-069-handoff.md) · [REQ006](../user/REQ-20261213-ATS-006.md) · [Summary](../user/WI-20261213-ATS-069-summary.md)

## Scope and DoD

- [x] Supply the WI067 owner inputs without reading an old app environment or introducing a plaintext TEST-key path. Verify the approved encrypted file digest, local SMTP hop and protected routing digests when present.
- [x] Validate the whole B1 public media inventory against an independent owner reference, create only new B2 files under the fence and compare both trees. Retain separate B1 and B2 private owner markers.
- [x] Implement bounded localhost-only probes. Run synthetic fault checks with no external or host connection, credential access, production operation, Git write or change to any previous candidate.

## References

The se injection follows .claude/config/context-injection-rules.json. Tier 0 core principles, development and documentation standards and glossary. Tier 1 security, quality gates and access control. Tier 2 AGENTS, project decision entry, React guidance, ADR-20261212-001, REQ003–006, WI029, WI032–033, WI038, WI046 and WI067. Cross-checked WI048 encrypted credentials, WI056 service launch, WI070 owner interface, the restricted SMTP handler, public capabilities DTO and list response. MA reported the current B1 count of 423 public files, per-file owner, group and mode, prior continuity binding and protected 43-byte SMTP hop mode 0600. The historical example used 0400. The approval and observed metadata must still agree during the real run.

## Evidence and reproduction

| Source | SHA-256 |
|---|---|
| [Host adapter](../../scripts/deployment/b2_cutover_host/field_service.py) | 5f861aa46a77012aaac922037faa8eed53e9285f8a0586e2ee71133ed46df3a0 |
| [Local test harness](../../build/WI-20261213-ATS-069/tests.py) | b39e623db51d7e7a1b6034b22be13d93223f2862486cf89384b7b1ba9af12d8e |

~~~powershell
python -I -B -S build/WI-20261213-ATS-069/tests.py
~~~

Run in the same checkout with WI067 synthetic inputs and WI046 bundle present. Python unit tests apply to this standalone host adapter. The first run passed three groups and exposed path-versus-handle timestamp differences in Windows temporary files. A separate synthetic 423-file check reproduced different ctime while the device, inode, size and mtime matched. Only the Windows test double omits ctime. The Linux path retains both timestamps and all ownership checks.

The final four groups passed in 20.863 seconds. The test captured and copied 423 synthetic files, including a multi-chunk file and an empty subdirectory, without reusing inodes. Changed readback bytes, bad continuity marker, lost writer exclusion, reuse of a populated destination, wrong protected hashes, an unexpected credential key, altered signup text and an empty catalog failed. The mail model confirmed only EHLO and QUIT. Directory flush, Linux metadata and private inputs were simulated. The model exercised no real SMTP, HTTP, DNS, SENS, TLS or systemd action. Temporary file trees were removed by the local harness.

## Caller and limits

1. The protected Linux owner calls build(config) once. Supply exactly CONFIG, with previous and bridge full mailbox paths, bundle and builder Path objects, WI043 consent values, manifest, independent policy_sha256, policy_docs and policy_pins for both HTML files, contact and independent contact_sha256, service_sha256, encrypted_sha256, toss_pins and smtp_sha256. Binary and routing references stay on host. This builder checks ciphertext and any existing TEST pin pair. The WI056 service alone receives decrypted TEST values and must verify them. The owner confirmed no B1 billing encryption material to carry over. Preserve the fresh B2 JWT and billing key material under separate protected custody before admitting writes. Never call the builder as a key rotation or after a partial cutover.
2. Use inventory(previous) for comparison only. The authorized independent members mapping contains 423 absolute B1 public file keys and exactly uid, gid, mode, sha256, size and type per entry. Stop on drift. Hold the operations lock and writer exclusion before copy_media(service, expected). The B2 public destination starts empty. Both private trees must contain only their respective .continuity-owner. Re-run verify_media(service, expected) around recovery. Preserve failed copies for reconciliation. File bytes are capped at 12,000,000,000 in aggregate with separate owner space and archive limits.
3. Pass health directly to WI067. Mail uses a greeting, EHLO and QUIT without authentication or delivery. App checks the public catalog and B2 policy and mail flags. The proxy probe verifies the normal certificate chain and hostname through loopback, exact index and policy bytes, no-store headers, catalog and the same capabilities. B1 recovery requires the prior redirect and public catalog. No trial order, login, download or playback count is produced.

## Risk and rollback

No live cutover occurred in this WI. The real filesystem, service listeners, policy date, credentials and protected references still require the MA's on-host review. Hold on any mismatch. Never rewrite source data, replace a failed destination, retry an uncertain claim, recreate secrets or restore a previous membership writer after OPEN. Follow WI067 and WI070 for eligible pre-admission recovery and leave independent checks to WI072.
