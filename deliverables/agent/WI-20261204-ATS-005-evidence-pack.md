# Backup and recovery Git checkpoint

The [handoff](WI-20261204-ATS-005-handoff.md) and [backup requirement](../user/REQ-20261203-ATS-002.md) define this local release. The checkpoint includes the December 3 WI008–010 implementation and evidence, December 4 WI001–004 commissioning and recovery evidence, and their supporting tests. The last real VPS trial remains [WI004](WI-20261204-ATS-004-evidence-pack.md). Release preparation did not connect to the VPS, start a backup, send mail or adjust a working firewall or timer.

## Staging decisions

The operator selected files individually, retained the public historical evidence boundary in the mixed scheduling runbook, and staged only the December scheduling material. The 12/03 WI007 backup alert excerpt supplies an evidence link needed by the byte-pinned WI008 document. The local full WI007 operational-mail document is preserved. The link from the [scheduled rollout](../../deploy/single-vps/backup/ONLINE-SCHEDULE.md) leads to the tested native receipt and scope.

The script at the shared Windows operator path contains the pinned SSH transport, scoped unlock session and CurrentUser DPAPI support required by the native backup, restore and monitor commands. The larger local Windows storefront operator stays in the worktree. Prior HEAD had no tracked script importing this new path. No card-entry, storefront, tunnel or checkout control action was included. The checkpoint's `ssh()` requires a verified out-of-repository host fingerprint and clears forwarding.

The host installer and Windows staging launcher accept the approved operator IP from a private routing pin. The source must be one canonical globally routable IPv4 address and must match the observed SSH peer before a write. HTTPS configuration reuses the recorded single address. This replaces the explicit site-specific address in the original installer. See the [private prerequisites](../../scripts/deployment/backup/daily_native/README.md). The projected candidate and installation helper are separate from the content-addressed native worker capsules, and this source checkpoint does not reinstall the live policy.

Excluded items include the historical raw manifest, private source references, SQL, music, release JARs, downloaded binaries, screenshots, customer data, test inboxes, routing pins, keys, DPAPI enrollment, receiver files, working receipts and unrelated mail/payment or historical document changes. Ignored workstation evidence remains available locally. The approved public record retains sanitized operating totals, source IDs, tests and capsule hashes.

## Verification

Verify the index using `git diff --cached --check`, scan staged bytes including partial blobs, and export the staged tree to a temporary directory for reproducibility tests. Run the backup suites and the full-restore test directory separately. `daily_native/manage.py package` and `full_restore_prep/full_manage.py package` build frozen local capsules without server access. One exact-format external archive test needs a local restic binary. Paid services, private pins and native machines are external inputs.

Before pushing, the release owner checks the reviewed staged tree. After pushing normally, compare the local commit ID with the actual upstream branch. These post-commit IDs belong in the final report.

The release review scanned all 88 staged paths with Gitleaks 8.24.3 and separately inspected their staged content for operational secrets and personal data. Both returned zero findings. The independently exported candidate reproduced the original operational daily backup capsule SHA-256 `d234459eea7e0eef5ab26bd10a0bf493baa7e1c920190a240c553e9365712237` and the final full-restore capsule `07a3bb38a5d873404390cb209a1e1a7e651c216391ff66a39bbe0d8e72245e3d` byte for byte.

The frozen candidate passed 392 distinct local checks: 369 backup/monitor cases including both address admission regressions, and 23 full-restore cases. Initial discovery skipped one Java bridge case because the exported tree had no compiled fixture. QA ran the offline Gradle 9.3.0 `testClasses` build, prepared its test classpath and reran that exact case successfully against the exported source. No unverified test remains among those 392.
