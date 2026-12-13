# WI-20261213-ATS-010 · B2 synthetic MySQL and JAR workload

2026-12-13 KST · qa-integ · Windows · main 0d2299e with pre-existing changes

## Scope and references

- [x] Prepared separate Linux DB and app roles for the WI007 synthetic dataset. Reused WI023's Java socket restriction, HTTP probes, settings, cold reader grants, WI007 seal and the historical sandbox layout.
- [x] Tested positive and negative cases in Windows. No live services, customer data, external calls, credentials, installation, Git changes or VPS actions.
- [ ] Actual Linux namespaces, loop devices, cgroups, AppArmor, package inventory, supervisor, DB import, HTTP tests and B1 continuity remain unverified.

See [handoff](WI-20261213-ATS-010-handoff.md) and [REQ003](../user/REQ-20261213-ATS-003.md). Injection via .claude/config/context-injection-rules.json. Tier 0 core principles, development, documentation and glossary. Tier 1 security and quality. Tier 2 docs/index, December 12 WI020/023 and rehearsal tooling, December 13 WI006–009 and the handoff's backup, scenario, evidence and policy pointers. No frontend changes.

## Source and results

New files in [b2_field_db](../../scripts/deployment/backup/b2_field_db/) with SHA-256 below. No extra runtime dependencies added.

- db_smoke.py 67BDE43E2509552974C10C411DC784E7DCA7FC3E5B6DC1354E7695E3BDBC8856
- guard.py B518D0E7022DEBD13BF95FD231F66FCF26DDE4356DBBF5E193C0DBB376C443DD
- replay.py C8AE3546FA889B752CA606CB8FA3EFCD642FFB957A0F4A8D79BAF3C010C457F0
- test_db.py BA66FE6DB25E379B65ABC35ED93EF48C8964E5E420B496AF729076AD06E22F25

Use python -I -B -S scripts/deployment/backup/b2_field_db/ followed by each filename without whitespace. guard.py is one-time only with an absent build/WI-20261213-ATS-010. WI023 pinned Java source compiled to FixtureSockets.class ff3823f7b4493f95be4064fc62c91dc56413917f90d809fa3eac6c13c838eadd. test_db.py -v passed 10/10. replay.py passed on both runs, including final run after explicit DML-denial and locking-read probes. Windows startup uses WI007 ZIP 4d0ed79adc25f7bc9397d36ea81021d5a857630265a85865de8335f9eb86a92d directly. Clean ephemeral MySQL 8 import, complete SQL model comparison before and after JVM, 52 tables and 8 rows. JVM with cold configuration accepted traffic after seven storage references, actual local 200, 206 x3 and 416, nine denials and unchanged nine hashes. Temporary tree removed after termination. No remote restic or Linux run implied. Windows uses an ephemeral database and port, private workspace and a JDK 17 socket guard. Linux uses a split read-only input tree, exact schema table names and row counts, the same guard and HTTP sequence. Its count check alone does not compare every column.

## Host contract and remaining work

Hold until independently reviewed host supervision is available. After WI009 revalidates the entire nine-file handoff under lock and stops the first service, independently revalidate tools, identities, mount flags and live capacity. Reuse separate dynamic OS users (61184–65519), distinct root filesystems, private writable scratch, private shared network namespace containing only loopback, no privilege, no host services or secrets, IPAddressDeny=any with only 127.0.0.1/32 allowed, AF_INET/AF_UNIX only, empty capabilities, no-new-privileges, seccomp, bounded service and group kill, both under existing 2 GiB slice and hard time limit. Use trusted Python 3.12, MySQL 8.0, JDK17 and dependencies. Verify effective identities/limits from outside. Probe model is not evidence of confinement.

- Both roles require /opt/lab/db_smoke.py, /opt/lab/seal.py and /input/password (fresh random 48 lowercase hex with no newline inside private roots), all root owned, read-only binds, no links. Run /usr/bin/python3 -I -B -S /opt/lab/db_smoke.py with exactly db or app. Empty 0700 role-owned /work comes from /work-{role}, empty /tmp and /var/tmp from /tmp-{role} and /vartmp-{role}. All writable mounts must share one 2 GiB ext4 filesystem, rw,nodev,nosuid,noexec. Prevent access to sibling data.
- DB alone receives /input/restored/database.sql, /usr/sbin/mysqld and /usr/bin/mysql, fresh 0700 /mysql and /mysql-run binds on /var/lib/mysql and /run/mysqld. The sealed SQL is loaded via the fresh synthetic server's own local socket. This is strictly for WI007 synthetic data and must not be used for an untrusted dump. DB user for JAR has only SELECT and LOCK TABLES. Verify DB listener 127.0.0.1:19306 and SYNTHETIC_DB_READY_52_8.
- App joins DB network only. App receives /opt/lab/FixtureSockets.class, /usr/bin/java, /input/restored/app.jar and only public and private trees including a pre-created private/.continuity-owner with the exact MARKER bytes defined in db_smoke.py. Empty inaccessible-to-DB /var/lib/mysql and no DB socket. Verify web listener 127.0.0.1:19480. Require child exit 0 and SYNTHETIC_B2_AUDIO_200_206_416. App JAR never receives a real key or live mailbox. No reverse proxy.
- Once app cgroup is empty, signal only verified DB supervisor main process with SIGUSR1 for final census. Require exit zero and SYNTHETIC_DB_STOPPED_52_8. On any ambiguity or failure retain HOLD and use only the independently verified owner to unwind both services and the lab. Never substitute production inputs. No live rollback performed.
