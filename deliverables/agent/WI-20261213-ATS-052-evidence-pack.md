# WI-20261213-ATS-052 · B2 TEST credential handoff

2026-12-13 KST · se · Windows and disposable Ubuntu Noble only. [Handoff](WI-20261213-ATS-052-handoff.md) · [REQ006](../user/REQ-20261213-ATS-006.md) · [Summary](../user/WI-20261213-ATS-052-summary.md)

## Scope, references and DoD

- [x] Add an isolated consumer and drop-in for the existing app service, bound to WI046 and the WI048 credential name and wire format. No changes to any existing product.
- [x] Use synthetic data throughout. Check wrong role, TEST format, approved digest, permissions, duplicate keys and B1 endpoint refusal.
- [x] Verify the local systemd credential handoff. Operator approval, actual host paths, database identity, final B2 media contract and provider behavior remain outside this WI.

Tier 0 core principles, documentation standards, development standards and glossary. Tier 1 security, quality and access policies. Tier 2 AGENTS, context injection, current decision entry, React guidance, ADR-20261212-001, REQ003–006, WI029, WI032–033, WI038, WI041, WI046 and WI048 per handoff. MA supplied the intended app unit, IDs, JDK options and dedicated database port. No agent access to private files, live host, Git writes, keys, real personal data, mail or remote service.

## Inputs and reproduction

| New file | SHA-256 |
|---|---|
| [b2-test-052.conf](../../scripts/deployment/b2_release_check/b2-test-052.conf) | 36a149dcb93def1a4ac5f6153b918d93a1998e39eb5e11d3a4de8769e7441b0d |
| [launch_052.py](../../scripts/deployment/b2_release_check/launch_052.py) | fcdb399f9122c8e6bb70850285a61fd73ddc6517e0d249237c0e021aef93a95e |
| [test_launch_052.py](../../scripts/deployment/b2_release_check/test_launch_052.py) | 3ec56fd9fad3beb152e5444b7cc08e5b9018bc194a8948b71d3ba884986f1c2d |

~~~powershell
python -I -B -S scripts/deployment/b2_release_check/test_launch_052.py
python -I -B build/WI-20261213-ATS-052/check.py 09
~~~

Choose an unused two-digit attempt number above 02. The local harness requires the WI035 pinned QEMU and Ubuntu inputs and the WI044 JAR. It creates a new no-NIC, 1536 MiB, single-CPU snapshot, masks SSH, omits host key generation and verifies the guest identity before any fixture setup. The guest generates only dummy tokens in memory. No real recipient, secret or billing process participates. Retain only aggregate results after the snapshot powers down.

The first Windows synthetic positive case caught a Windows path separator difference. The launcher now compares the fixed JAR using POSIX spelling. The focused case and all nine tests passed. Cases cover WI048 canonical JSON, duplicate and extra keys, malformed, overlong and LIVE data even when pinned, role mismatch, stale configuration and sender pins, dangerous environment overrides, exact command and credential ACLs. B1 port 13306, 3306 and other endpoints failed even with revised digests.

The [first guest](../../build/WI-20261213-ATS-052/01/result.json) refused startup with 217/USER because the disposable image lacked the target account. The [second guest](../../build/WI-20261213-ATS-052/02/result.json) supplied the matching synthetic account, verified the read-only credential directory, per-file ACL limited to root and UID 999 and service cgroup, then stopped. No access expansion was applied to the target.

The [third guest](../../build/WI-20261213-ATS-052/03/result.json) used the prior fragment af0941525a060501514f9c2fc0a9724856d98ecce270ff9aca73d069f93a5790. It completed the credential-only check in 159.7 s. WI048 performed real local systemd host encryption and read-back of synthetic values. The launcher pinned the actual WI044 JAR. A disposable executable standing in for Java at the exact JDK path checked digests from the child environment, public arguments and exclusion of unrelated environment values. The application was never started. Public approval file permissions and a changed TEST digest each produced status 78 without the child. The journal, command line and named test files showed no plaintext TEST pair, the mount was retired, inputs rechecked and the VM shut down. This initial fragment is superseded below.

## Storage and unit boundary

The [fourth guest](../../build/WI-20261213-ATS-052/04/result.json), receipt SHA-256 90a767a8514dce7426b6177664a7cc2cab2dceb2dbe388688792d66119a4f621, verified the revised fragment in 135.0 s with the same positive and negative handoffs. Even with both old trees expressly writable to the service in the base fixture, the probe could neither read sentinels nor create files there. The ledger remained writable. The host fixture compared every sentinel and both directory inventories after service stop. Inputs remained pinned, no residual temporary files. A generic console failure token was present with the intentionally refused starts. The receipt does not attribute every guest boot message.

The B1 service has Requires and After edges to its existing database. A service drop-in cannot remove those dependencies. Never apply the fragment to that unit. The isolated validation assumes a separately approved replacement base definition of the same unit name without B1 dependencies. Its own startup, shutdown, fencing and database ownership require independent review. The MA field report also identified inherited write access to both existing media trees. The revised fragment clears ReadWritePaths and masks both trees with InaccessiblePaths. Only the exact exclusions ledger is added back as writable. The runtime's WI046 arguments retain their two existing path strings. They cannot provide a working B2 media service under this fragment. No substitute directory, unreviewed bind mount or implicit fallback is configured. A separate approved storage contract, isolation of the complete B1 copy and revalidation of app and backup paths must precede any real writer.

## Operator handoff and bounds

1. Require a single approved B2 writer under a replacement atstudio.service in system.slice, UID 999, GID 988, no shared identity, no competing service, conflicting drop-in, pre/post hooks or ambient overrides. Verify actual host unit, Python 3.11+, JDK, protected directories and write paths separately. Do not apply the fragment to B1 or LIVE. Retain the B1 fallback and reconciled data fence.
2. Require the WI046 JAR at the fixed release path and assets matching the WI046 inventory. Install the reviewed launcher and exact WI046 runtime.py and policy_046.py as separate root-owned immutable inputs under /opt/atstudio/b2-launch, outside the worker's release tree. The launcher checks the JAR, library digests and path ownership. MA independently verifies the launcher and drop-in hashes, mail archive, sender, ledger, continuity mailbox, policy approvals, media, target service and database identity before attachment.
3. The B2-only root-managed /etc/atstudio-b2-launch/non-toss.env must contain exactly the three SPRING_DATASOURCE fields URL, USERNAME and PASSWORD, JWT_SECRET, PAYMENT_BILLING_KEY_ACTIVE_KEY_ID, PAYMENT_BILLING_KEY_0_ID, PAYMENT_BILLING_KEY_0_SECRET, MAIL_PASSWORD and APP_MAIL_BILLING_CONTACT_EMAIL. Use approved server inputs only, root 0600, no shell interpolation. The URL is restricted to loopback port 13316 and the existing schema name with the three reviewed JDBC options. This does not establish MySQL UUID or migration readiness.
4. A separate approval.json in that directory must be a single root-owned regular file, group 988, mode 0440, under root-controlled parents. Keys are pins, database, manifest, consent, bridge, continuity and sender_sha256. The database map covers the first four fields by SHA-256. The pins map covers the other five fields and both WI048 independently approved TEST role digests plus policy. Use the reviewed consent manifest and bound values, approved capture paths and WI046 sender archive digest. No TEST values belong in either file. Confirm exact contents, no extra ACLs and no overrides before launch.
5. The fragment resets inherited command, environment file and loaded credentials. Only the encrypted WI048 atstudio-b2-test object is attached. The consumer checks the named read-only systemd mount, exact Noble ACL, owner, inode type, link count and size. Only approved TEST values and the bounded WI046 configuration reach the fixed Java path via execve. The encrypted source and approval inputs stay separate. No application flag or provider URL can be supplied by a caller. Invalid input exits silently with 78 and prevents restart on that status. The child retains the existing heap bounds. The current credential-only setup grants no operational media or bridge writer.

The service process necessarily receives the pair in memory. A privileged host or process sharing its UID can read sensitive material. Existing FFmpeg child configuration uses an OS-only environment allow-list. This check cannot attest against host-level instrumentation, swap, future child code, application logging, payment or SMTP behavior. Do not dump process environments, units with secrets or credential contents to logs. Abort on unsupported mounts, permissions or drift. Local rollback withholds the new files. Before any future authorized rollback, fence writers, detach the B2 drop-in and encrypted credential from the unit, verify no B2 process or mount survives, preserve claims and exclusions, then follow the approved DB recovery procedure. No automatic return to stale B1 data. WI054 reviews field preconditions separately.
