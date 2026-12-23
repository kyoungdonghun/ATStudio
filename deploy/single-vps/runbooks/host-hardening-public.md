---
version: 1.0
last_updated: 2026-12-23
project: ATS
owner: PG
category: guide
status: stable
dependencies:
  - path: ../../../deliverables/agent/WI-20261010-ATS-019-evidence-pack.md
    reason: Original review and documented corrections
  - path: ../CONFIGURATION.md
    reason: Service ownership and configuration contract
---

# Staged host hardening checks

This public summary preserves the checks from the [October 10 review](../../../deliverables/agent/WI-20261010-ATS-019-evidence-pack.md).
The recorded hashes identify the locally retained original. This edition omits
host observations, personal recovery details and provisioning commands.
The [December 23 review](../../../deliverables/agent/WI-20261223-ATS-033-evidence-pack.md)
covered source files and synthetic tests only.

## 1. Scope and recovery

Use this page to review the original setup. It grants no authority to change
an existing installation. In particular, neither maintenance nor a clean source
checkout calls for account creation, service restarts or a database probe.
Before any separately approved host change, verify the target and a working
independent recovery session. Preserve configuration copies, permissions and
service states privately. Stop if any identity, include order, override,
recovery route or prior operation is unresolved.

## 2. Administrator checks

Review [90-atstudio-admin](../../../scripts/deployment/host-hardening/90-atstudio-admin)
as a full administrative grant. Check the complete sudoers policy with its
native validator. Require a new, independently authenticated session to prove
both administrator identity and the approved privilege level. Keep a separate
recovery route available until acceptance. Never record key or password input.

## 3. SSH checks

Compare [00-atstudio-admin.conf](../../../scripts/deployment/host-hardening/00-atstudio-admin.conf)
against the effective policy for every applicable connection context. Check
include order, conditional settings and unchanged listeners. The staged
[sshd-validation.conf](../../../scripts/deployment/host-hardening/sshd-validation.conf)
is a temporary validation wrapper. Keep it out of the installed drop-in tree.
Require public-key authentication, denied remote root login, disabled password
and forwarding methods, and working interactive administrator access. A failed
login alone cannot establish which methods the server offers.

## 4. Service identity and directory layout

Use the [layout contract](../../../scripts/deployment/host-hardening/check_layout.py)
and [configuration guide](../CONFIGURATION.md) to review ownership, permissions
and separation of service data from release and configuration files.
An empty-host preflight must reject any occupied target. On an existing host
review the installed layout, including ancestors, ACLs and mount aliases.
Preserve unexpected paths for review. Avoid recursive repairs.

## 5. MySQL: Validate, Bounded Internal Probe, Stop Again

The original first-host test required a stopped and masked database and an
inactive, masked web server. **Do not apply that procedure to a running pilot.**
Review the [MySQL template](../mysql/atstudio.cnf) with the actual service
options, includes, persisted settings and listener constraints. The historical
standalone validator used a root-owned copy outside the include graph in a
location readable under AppArmor. Require both standalone and effective
configuration validation. Keep the security profile enforced.

In the separately approved empty-host test, only the surveyed database mask
could be lifted for a bounded 60-second start. A timeout leaves the job
unresolved. Request a stop immediately, verify termination and queued jobs
within 60 seconds, and hold on uncertainty. Never retry a start blindly.
The expected listener was loopback only, without an X or administrative port.

The following excerpt preserves the historical read-only query for offline
review. It assumes a privately verified local socket, a trusted root-owned
environment and an exclusive maintenance window. Inspect only the presence of
client option files. Stop before the query if either guard fails, a path cannot
be inspected or the socket authentication policy differs. Never supply a
password or read a credential file.

```sh
test ! -e /root/.mylogin.cnf && test ! -L /root/.mylogin.cnf || exit 1
test ! -e /root/.my.cnf && test ! -L /root/.my.cnf || exit 1
timeout 10s env -u MYSQL_PWD -u MYSQL_HOME -u MYSQL_TEST_LOGIN_FILE HOME=/root mysql --no-defaults --protocol=SOCKET --socket="${MYSQL_SOCKET:?}" --user=root --batch --skip-column-names --execute="SELECT @@global.bind_address, @@global.port, @@global.innodb_buffer_pool_size, @@global.max_connections, @@global.local_infile, @@global.general_log, @@global.slow_query_log, @@global.time_zone; SELECT COUNT(*) FROM information_schema.plugins WHERE PLUGIN_NAME = 'mysqlx' AND PLUGIN_STATUS = 'ACTIVE';"
```

Compare the result with the template and require zero active X plugins. The
original test ended with a bounded stop even on failure. Verify inactivity,
no listeners and no pending starts before restoring the original mask.
This describes the initial test only. Later service state needs fresh evidence.

## 6. Journal policy

Compare the [journal template](../journald/atstudio.conf) with all four
drop-in directories.

- `/usr/lib/systemd/journald.conf.d`
- `/usr/local/lib/systemd/journald.conf.d`
- `/run/systemd/journald.conf.d`
- `/etc/systemd/journald.conf.d`

Resolve identical basenames by directory precedence, then sort the effective
basenames together with `LC_ALL=C`. The corrected destination
`/etc/systemd/journald.conf.d/zz-atstudio.conf` must follow the vendor
`syslog.conf` and any competing assignments. Verify the merged policy,
retention, forwarding and independent log consumers. A synthetic receipt
proves only that the message arrived. Changes to retention can retire old
records irreversibly. Preserve logs and avoid forced rotation or deletion.

## 7. Recovery and evidence

Before restoring approved prior settings, match each changed file to its
recorded identity. Stop on drift or partial state. Keep the recovery session
open through native validation and independent access checks. Preserve
accounts, files, ledger history and unresolved results. Report aggregate
outcomes and point to protected evidence without exposing host identifiers,
private paths, secrets or log bodies.
