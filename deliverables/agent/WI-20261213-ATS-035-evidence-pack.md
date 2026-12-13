---
version: 1.0
last_updated: 2026-12-13
project: ATS
owner: se
category: evidence-pack
status: stable
related_wi: WI-20261213-ATS-035
dependencies:
  - path: WI-20261213-ATS-035-handoff.md
    reason: Delegated local scope
  - path: WI-20261213-ATS-031-evidence-pack.md
    reason: Frozen lab input
---

# WI-20261213-ATS-035 local B2 supervisor entry

## Change summary and scope

- [x] Added an isolated Linux stdin entry for the exact WI031 lab, a bounded child, temporary proof placement and local outcome custody. It uses the original WI031 supervisor, WI029 application and old opaque worker. No earlier source, fixture, claim or digest changed.
- [x] Windows offline verification passed on 2026-12-13 KST at main 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 with existing modifications. No remote connection, Linux privilege, real claim, installation, live input, B1 operation, network test, cost or Git write by se.
- [ ] MA owns all host observations and execution. The Windows tests establish no service startup, actual backup, AppArmor acceptance, operational restore, schedule, host continuity or native cleanup.

## Reference documents

The [handoff](WI-20261213-ATS-035-handoff.md) supplied the following pointer groups under .claude/config/context-injection-rules.json for se implementation and tests.

| Tier | References | Purpose |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope and evidence |
| 1 | docs/policies/{security-policy,access-control-policy,quality-gates}.md | Access, isolation and checks |
| 2 | AGENTS.md, docs/index.md, docs/standards/evidence-pack-standard.md, docs/templates/eval-report-template.md, December 12 REQ008 and WI001/045/047, December 13 REQ002–005 and WI006/009/010/011/016/017/019/020/029/031/033/034 | Operator scope, frozen inputs and prerequisites |
| 2 | scripts/deployment/backup/{b2_field_host,b2_field,b2_field_db,b2_field_pack,b1_final,b1_transition}, scripts/validation/verify_b2_wi031.py and the named build inputs | Existing contracts and identities. UI pointers remain contextual. No UI edits. |

## Evidence pointers

| Artifact | SHA-256 |
|---|---|
| [field.py](../../scripts/deployment/backup/b2_field_run/field.py) | c6726ce8851c08e985d80e364d18d05f041b5bf281e45e2bdad1345f200ac88e |
| [test_field_run.py](../../scripts/deployment/backup/b2_field_run/test_field_run.py) | 5a4750ac579e1b45eb9e56a19f67e1426d5b7bd6f75a5aa9463eb10bc75b7310 |
| build/WI-20261213-ATS-035/second.log | db291952a7483052bef7e246bb72ef9db5e459556d87f3f3126603760be97085 |
| build/WI-20261213-ATS-031/lab.zip | c60d7ecd68b6af7cf15be2212bc562974033c1a218c73ec462ffc20e5c432332 |

The [Korean summary](../user/WI-20261213-ATS-035-summary.md) links to this record. In field.py, lines 42–119 enforce the input shape and exclusive scratch inventory, 121–207 verify exact bytes, runtime, admission, supervisor and B1 identity, 210–282 handle interruption, cleanup and the watchdog, and 285 onward preserve claim and outcome.

## Reproduction and results

From the repository root on Windows with Python 3.14, run the scoped standard library suite.

~~~powershell
python -I -B -S scripts/deployment/backup/b2_field_run/test_field_run.py -v
~~~

Initial first.log passed 14 tests. Expanded second.log passed 17 of 17 in 0.872 seconds, including those original cases. Zero errors, failures or skips. Audit hooks denied network, subprocess and native operations. Actual archive extraction, module loading, nine-member seal verification, original proof comparison, scratch inventory and tamper rejection ran locally. Windows substitutes POSIX ownership and mode semantics for fixture operations. The host supervisor, Linux wait status, process interruption, incomplete receipt and tool failures were simulated. The application and DB were never started in these tests.

## Operator contract and rollback

Only MA supplies a separately authenticated stdin source and the protected lab ZIP. The exact pinned command shape is given below. Select a single mode and substitute the four independently reviewed SHA-256 values in this order. A clean check returns READY. A run consumes an exclusive claim before the supervisor and requires VERIFIED, positive file samples, continuity, unused lab and cleanup. Inspect reads records without attempting a run. Compare pilot digests and the independent operational observations.

~~~text
/usr/bin/python3 -I -B - MODE MYSQL_SHA MYSQLD_SHA JAVA_SHA PYTHON312_SHA
~~~

Use check, run or inspect. The host probe depends on the OS Python site. The temporary worker path must be absent before admission. Check uses a 55-second soft timeout and an 80-second child limit. Run uses 990 and 1100 seconds. Allow transport overhead. The parent ignores a connection hangup and retains an exclusive claim and result locally for run. A hard cutoff or lost parent may leave partial work. A missing or incomplete outcome requires custody reconciliation. No autonomous retry is supported.

Keep prior receipts on any uncertainty. Inspect scoped units, loop ownership, the lab mount, scratch, B1 service identity, timer and locks before further action. The wrapper removes only its unchanged scratch after inventory checks. MA retains responsibility for reconciling and removing its own staged ZIP, custody records and empty directory after local evidence retention. An interrupted or altered tree must remain on hold until identity is proven. No rollback was needed for the local tests. WI038 owns the independent review.

## Successor after the first field hold

MA reported that the first check succeeded and the first run stopped during DB pre-start. The file probe had exited successfully. DB work directories were root-owned and empty, and the control process received SIGTERM about 28 milliseconds after startup. Four transient definitions remained. The wrapper reported the last unused-lab check, masking the original exception. Keep this first attempt as HOLD. The exact trigger remains unproven. MA owns the first receipt and scoped reconciliation.

One plausible cause is sampling a control PID while systemd prepares the process. The original code sampled its dynamic identity immediately. [build_v2.py](../../scripts/deployment/backup/b2_field_run/build_v2.py) produces a separate entry with a distinct claim and exact before/after digests. It derives only two supervisor sources in temporary scratch before import. The original archive, payload, services and supervisor scripts remain unchanged. [host_v2.py](../../scripts/deployment/backup/b2_field_run/host_v2.py) supplies the following additional checks.

- Wait at most five seconds inside the existing start deadline for the expected interpreter inode, exact command, same service invocation, PID and substate. Keep all prior namespace, privilege and cgroup checks. Apply this to control and main processes for file, DB and app roles.
- On an already failing unwind only, after a successful stop command, reset a failed trial unit only for an exact managed unit and matching invocation with failed signal or exit-code, empty cgroup, zero PIDs and no job. Continue to require inactive state before release. The original trial stays failed. Uncertain identity or cleanup still holds.
- Report a bounded chain of sanitized exception classes and source positions. Preserve a list of any scoped reset actions. The chain excludes exception text, command output and private paths.

| Artifact | SHA-256 |
|---|---|
| build_v2.py | e95e3903f432a547214a5053c1fc4d83d50799fb30969c067e94fdec9117cfa0 |
| host_v2.py | 8f8974d67e9fcfbc6f5826cccbb8903731d0f45197ec29a43c3645f698ad254d |
| [test_v2.py](../../scripts/deployment/backup/b2_field_run/test_v2.py) | 8d52a0e15e91e3525128173dce841ecd2f937bd63c6c65f0b6e9d3e4f0fc48f6 |
| build/WI-20261213-ATS-035/field_v2.py | 3a134852d34dd01ee2c2832111eeed90f859683bce1f8cc12259b616d7e43940 |
| Derived owner.py | 892cc13707956033d4a9206c16f786d17d5421da7b77c4b853237ad5ce58b654 |
| Derived phases.py | 87da95d409350c00252e932173bb63741565fb36b24f0ed8432d455e99094b66 |
| build/WI-20261213-ATS-035/v2-first.log | baa47651b4f55651f8debd0a445deff20cb0f8d52c7d0957cf2495c5075fa300 |

First exclusive local creation with `build_v2.py --build` succeeded. Reproduction verified all three successor digests. The 28 Windows tests passed in 1.037 seconds with zero skips. These include the earlier 17 cases, all three process roles, deadline, invocation change, wrong command, rejected namespace, foreign unit and failure preservation. Linux process and stop behavior are mocked. Review MA evidence for native results. Never reuse a prior claim.

~~~powershell
python -I -B -S scripts/deployment/backup/b2_field_run/build_v2.py --check
python -I -B -S scripts/deployment/backup/b2_field_run/test_v2.py -v
~~~

## V3 diagnostics and V4 protected home verification

MA reported the v2 DB worker had reached start and exited with status 2 in about 27 milliseconds. Its only output was HOLD. The worker failure remained a failure after the scoped reset. MA reported successful cleanup, unchanged pilot identity and an unused lab. No native success can be inferred from those facts.

[build_v3.py](../../scripts/deployment/backup/b2_field_run/build_v3.py) derives the v3 entry from pinned v2. It retains the 96-byte role result limit, records only validated numeric metadata and fixed failure classes through [diagnostic_v3.py](../../scripts/deployment/backup/b2_field_run/diagnostic_v3.py), and captures a failed role before cleanup. A confirmed failed startup exits early. Initialization uses the same disabled file import/export setting as the running database. This last restriction was precautionary. No MySQL initialization error had been established. Numeric line positions, return code, errno, database error numbers and an allowlisted log category exclude free text. The DB subprocess diagnostic stream is temporary and private to the synthetic workspace.

MA reported that v3 reached the negative-path preflight and returned O, lines 455/346/346 and errno 13. The wrapper reported unchanged identity, unused lab and completed cleanup. The source at 346 checks a tuple of negative paths. The evidence identifies the expression, without naming a single path. The systemd protected home is the leading explanation. A local simulation of a denied SSH metadata lookup reproduced lines 346/346 at the same expression.

[build_v4.py](../../scripts/deployment/backup/b2_field_run/build_v4.py) checks an empty root-owned underlying lab home before each DB or app launch. The worker requires a single covering mount, no nested mounts, root ownership, mode zero, denied read/write/search and EACCES on the SSH metadata lookup. Other negative checks and service settings remain intact. The correction adds no access. Keep the three previous field holds, claims and local test failures. Native v4 results remain with MA.

| Artifact | SHA-256 |
|---|---|
| build_v3.py | 6db42af3772eb88dc53593ecbd7399016a843364cced1de9a4fdb21aa702ded0 |
| diagnostic_v3.py | ac469a1510f2fa16635f236f2d66901ba9d1ee47d8237dd1936d60ed2d055703 |
| test_v3.py | 60f43065b3d6f850047845b6f72381b20b964f90eb58c4e6a2c9a65e5eb66ce0 |
| v3-third.log | cdf0489472fca1c444f8b5680e401a6092e49a1e9117d3d25f526b5ca0fb9828 |
| field_v3.py | b946e19ca6567c785b596a3ace35e6a09242e672d721c0f9c3616af747e3025f |
| v3 db_smoke.py | 4ad4b6994265a726d17127b7e52a6cb80d299807cdbe97b33d7477b7cc309bb3 |
| v3 phases.py | f9903c5325d5fe722342b94a1fe13a03e6c26114bcd4be3752ec72e837781d59 |
| build_v4.py | f490f251a5b281175338ca0febf76a9526b3a6e9f4accb8537484debe51b5f79 |
| test_v4.py | 77749ea809ce7b9e0221e5696d479498ed5a00bc7cb8ec243621b4e3208f3e35 |
| v4-second.log | ff135e575c5ed875d0d4cd20215023f49a52a48efc345d0307a47ab31245dc5e |
| field_v4.py | eb7d3d01a88a629a35353a6ecc1dfb709a626421a65e784b4a486b5646aace99 |
| v4 db_smoke.py | b3214a4c1a116c8de73fbf6afae7ebca34ba2ee0f1569404ddc5045782913749 |
| v4 phases.py | d3db67fea4a051d24bb631301931091fc639a6c92dd2296195bb00acf04858cd |

The ignored build folder retains each generated entry and its logs. V3 and v4 use the v2 owner. One exclusive creation per version succeeded. Read-only reconstruction reproduced the entries. The first v3 test fixture missed Owner, then expected line 237 for a two-line subprocess call attributed to 238. Corrections affected the mock and expected line range. The third run passed 35/35 in 0.896 seconds. The first v4 fixture placed dont_write_bytecode on the wrong synthetic namespace. Its correction yielded 39/39 passed in 0.955 seconds. These nested suites include the predecessor tests. No native actions by se.

~~~powershell
python -I -B -S scripts/deployment/backup/b2_field_run/build_v3.py --check
python -I -B -S scripts/deployment/backup/b2_field_run/test_v3.py -v
python -I -B -S scripts/deployment/backup/b2_field_run/build_v4.py --check
python -I -B -S scripts/deployment/backup/b2_field_run/test_v4.py -v
~~~

## V5 JVM observation

MA reported DB readiness for v4 followed by an app startup hold with JVM return code 1 and the generic Spring startup failure marker. [StorageCaptureMailbox](../../src/main/java/com/atstudio/atstudio/service/storage/StorageCaptureMailbox.java) requires exact POSIX ownership and permissions. The static synthetic passwd file contains only root. V5 examines whether the JVM resolves the dynamic owner consistently. No owner override, additional account, changed access, fallback or app setting was introduced.

[FixtureIdentity.java](../../scripts/deployment/backup/b2_field_run/FixtureIdentity.java) compares the JVM user with the name Java resolves for the preassigned work directory under the same sandbox and FixtureSockets policy. The class is exclusively written to app-private scratch, checked and released after the probe. [java_v5.py](../../scripts/deployment/backup/b2_field_run/java_v5.py) maps an app failure into closed identity, issue, exception and source-frame code tables before the host decoder receives it. The 96-byte result limit remains in effect. The local tests use simulated Java responses. No Linux/JVM behavior follows from the local simulation.

| Artifact | SHA-256 |
|---|---|
| FixtureIdentity.java | 076f7591711553997f8affac42a58470a40ec8ff27a66371f3bdd61503961bb5 |
| FixtureIdentity.class | b92f1c4f35ed4875d106cd5440d3af212bae0c5a8cbf052e2aede0066f077c6c |
| build_v5.py | 89a309ce1675dcfcb331598bad87d8f14d049bdd0c3503fddf8f2fe30b30caef |
| java_v5.py | 109091347982c17e0746947a99650839fdd9be0587e9eb33ed3b73ffdfae0935 |
| test_v5.py | 23c7c742c2573ae07cf58b2759bb1738befabb3042622718cdaa19b9e54257b3 |
| v5-first.log | 00a4b6c16ccefb451c67b3a45734a20b89ad8bd44a271bedb56489da9086280c |
| field_v5.py | c14619242240d986b91f4715cfcab4c76a2a707b5497dd73a481b8c45bbda93c |
| v5 db_smoke.py | c00f49c37a31190fbd53cf4f9516adbedf7d8bfd676c92397a18d03ed33af62c |
| v5 phases.py | 5435ca412858e9bf5ba0c97031b56ef0731d0b8bc0cb8840aac40fa38f4dd13a |

Javac 17.0.12 compiled the standalone class using `--release 17 -proc:none -g:none` in the private WI035 build directory. The initial offline builder rejected a 63-digit class digest transcription before any output. Correcting the string against the original compiled class enabled the exclusive build. Read-only reproduction matched. The local suite passed 43/43 in 0.933 seconds including the previous cases.

~~~powershell
python -I -B -S scripts/deployment/backup/b2_field_run/build_v5.py --check
python -I -B -S scripts/deployment/backup/b2_field_run/test_v5.py -v
~~~

## V6 private application identity

MA reported NUMERIC_MISMATCH from v5 and rejection at StorageCaptureMailbox.secure line 286. This establishes a concrete identity mismatch in that role. The original failure remains HOLD. The separate [v6 builder](../../scripts/deployment/backup/b2_field_run/build_v6.py) preserves the original Java application, owner checks and previously sealed artifacts. No JVM identity property was set.

[account_v6.py](../../scripts/deployment/backup/b2_field_run/account_v6.py) adds a single read-only passwd bind to the synthetic app unit. Its backing file belongs only to the new trial image. The pre-start control process must already have the exact, independently observed dynamic UID, GID, unit username, invocation and private view. The DB must retain a separate identity, its original root-only file and the expected private listener. Before work release, the controller appends exactly one locked, non-login record to the exclusive root-owned backing file, changes it to 0444 and checks the result. The worker checks the file and NSS mapping against its real IDs, then requires the same Java probe to return MATCH. No user is added to the host. The original rootfs and DB view stay unchanged. This changes the app unit definition compared with the historical syntax-only observation.

| Artifact | SHA-256 |
|---|---|
| account_v6.py | 721f00dd1c3f51906741e52a26ace0538542cd97ec0e362547cd21427e9f35ec |
| build_v6.py | 6917eff07832156b217e2faac3953b766fd030eecf18d9b778a939688a983894 |
| test_v6.py | fe85bfc27b701286adbf9fd5399e393c5cde04b211cf84e2b29927fc86b77b03 |
| v6-first.log | 3ab6c7698251a878657edd16af43129e99ee7019cfa0afaeb1951962457314a1 |
| field_v6.py | c87103d77b32972fa1fa943ae4b197347c5f8bb923e8e8e2cd9b152f290e51d6 |
| v6 db_smoke.py | eca84e15d9713ea2ea5f9cbb0dc68d7aeecf3b6486aba2e864aabbc53d424a39 |
| v6 phases.py | 14ea3a2e4fa3381ab2e9ec9192a40556ce5506c0609bd5f1b9dd24d37a4b48c8 |

First local exclusive build and repeatable check succeeded. V6 passed 48/48 in 1.124 seconds. Tests include the earlier 43, new unit rendering with an isolated baseline, simulated controlled assignment and rejection of drift or identity mismatch. The Linux mounts, live UID assignment and actual app startup require the operator's evidence. These local tests provide no authority to operate the host.

An additional read-only render used the actual unpacked v6 sources, a 32-character synthetic trial of repeated digits 2, and all allowed extra read-only mounts. The DB body was 2,794 bytes and the app body 3,073 bytes. Verified the exact original root and NSS records against workspace.layout, the app-only bind and generated user against app_record, both roles' isolation directives and cleanup of the temporary source tree. This was a Python render on Windows.

~~~powershell
python -I -B -S scripts/deployment/backup/b2_field_run/build_v6.py --check
python -I -B -S scripts/deployment/backup/b2_field_run/test_v6.py -v
~~~

## V7 denial timing and cause

MA reported that the v6 worker reached MATCH, completed HTTP assertions and failed the final log check at db_smoke.py line 175 after the explicitly requested JVM shutdown. The return code 143 is expected for that shutdown. The socket marker alone cannot locate a blocked check relative to the stop. Keep v6 as HOLD.

The local Tomcat 11.0.24 core matched the embedded WI029 JAR member SHA-256 e7b966dcaac8c5ffa4f10e44031ebf5b71f2123560c08ac8b7120028615aea08. JDK 17 javap on AbstractEndpoint and NioEndpoint showed that unlockAccept can call Socket.connect on its own listener. The initial bare javap command was unavailable and a separate compiler lookup encountered a denied path. Used the existing JDK 17 binary without changing access.

[guard_v7.py](../../scripts/deployment/backup/b2_field_run/guard_v7.py) reproduces the WI010 guard exactly before adding a denial classification. Original source SHA-256 e73ed79cc4f9a2593e539a744da96c7338827a473101d2eb4836d92f258a099d and class SHA-256 ff3823f7b4493f95be4064fc62c91dc56413917f90d809fa3eac6c13c838eadd. The classification requires exact loopback, the configured web port, Socket.connect and AbstractEndpoint.unlockAccept. The guard always retains the original rejection. [build_v7.py](../../scripts/deployment/backup/b2_field_run/build_v7.py) measures the log boundary after terminate returns and before waiting. Launch denial, multiple categories, malformed markers, extra errors and all post-stop denials still hold this version. No network permission was added.

| Artifact | SHA-256 |
|---|---|
| guard_v7.py | f29617a0b039bc67df8f7ff8707be975697b97dc6c52639b92d90511613d6fbd |
| guard_v7/FixtureSockets.java | 199551c8af6163c7a821cca69aa7654e619cd39323ac523353d1e26ca87b6d5a |
| guard_v7/FixtureSockets.class | 33cf87342fc6f1c83e4fbd2e1f580b935503400a3b9c84243adb33d7556bae6f |
| GuardCheck.java | 0af673390851c652be2bb126cb391c30c7879f8108e129a02f53b9d5f99c3f7e |
| build_v7.py | 8e42f18641c13872d5bdf2d179740a74410602d018f1a7cadadbfc96c41bf8a7 |
| test_v7.py | a447de1f51505fa1149e190c61484ebf3201fac33071dc5b01243770213b200a |
| v7-second.log | 19d19c6af8099a12c9289c81c014bac86f05a9213c079ebdbd53591e5e8b1e03 |
| field_v7.py | b51004c814e1d394a9ada3202e9e7d371bd9d20cd52b117958f0530c50034d29 |
| v7 db_smoke.py | 6a48560a02b24a22eb71337c52d10125c2e45615af2e61afb0e65ccf258f91e8 |
| v7 phases.py | 9a2d18705afe0b9e45554ad89c1b1c8df842ec206864fa7b042609b7b39153d1 |

Using Javac 17 with `--release 17 -proc:none -g:none`, both original and diagnostic guard classes passed GuardCheck, four permitted and nine denied method checks each. No actual connections, listener, DNS, child launch by the probe or multicast. Check logs are guard_original-check.log and guard_v7-check.log below the WI035 build directory. The first Python discovery included an extra copy of the prior class with stale line assertions. After removing duplicate discovery, 52/52 passed in 1.029 seconds. The dated executable did not change.

~~~powershell
python -I -B -S scripts/deployment/backup/b2_field_run/guard_v7.py --check
python -I -B -S scripts/deployment/backup/b2_field_run/build_v7.py --check
python -I -B -S scripts/deployment/backup/b2_field_run/test_v7.py -v
~~~

## V8 exact shutdown receipt

MA reported AFTER_SIGNAL, MIXED and CLEAN_OTHERWISE from the v7 run. This is a failed attempt. Those three labels cannot establish which kinds were mixed.

[build_v8.py](../../scripts/deployment/backup/b2_field_run/build_v8.py) preserves the exact v7 guard and its rejected operations. [shutdown_v8.py](../../scripts/deployment/backup/b2_field_run/shutdown_v8.py) records only explicitly blocked loopback web-port requests from Socket.connect inside Tomcat AbstractEndpoint.unlockAccept after SIGTERM, separating the pause path from the other unlock path. The boundary is the byte length measured after terminate returns. The application must already have passed all prior checks. No active-phase denial, unknown event, missing signal proof for a rejection, unverified exit, extra log error or changed ledger can be accepted. Any such error results in HOLD. A run with zero rejections still requires an explicit zero-count receipt. No permission was added.

A verified app result requires its original success line and one exact count line. The controller validates this only after checking process identity, exit and empty cgroup, then stores blocked_wakes in the wrapper outcome. The database result, post-app census, ordered cleanup and continuity checks remain independent gates. App success alone does not imply a completed trial.

| Artifact | SHA-256 |
|---|---|
| build_v8.py | e37b52370d326dd64487f2869565999738e109bceaa71f84532af8937b83f0db |
| shutdown_v8.py | 7825c3795aae52ab60fe8155edb2070d3cf79d839caaa9200a38a6f83552771f |
| test_v8.py | 79ee7f477c31e93a84a2075a6067242ca2865e323ef73f3304e0137c875f8409 |
| v8-first.log | bc97d9b980d331bc2f44865a1f8051c3ca8acdb7621ffbd9e0ea8fe632688ade |
| field_v8.py | 15771e0a07ddc0cd7ba84fcdb15f510ae122b69ab1b219eb5e9cde366222b870 |
| v8 db_smoke.py | 4cc3fb9cc6d49231341b419ba087837f59bf62e353c2ca303848c0a097b602c1 |
| v8 phases.py | c171a4eef971641c4f5e789a66a043d6fb59c866d0d3f6294c353c02606a9f95 |

The first local v8 test run passed 58/58 in 1.089 seconds including the earlier regression cases. First exclusive build and read-only reproduction matched. WI038 separately reported 78 classification combinations, eight valid and 70 held. Keep this independent evidence distinct from the implementation suite and the operator's actual field result.

~~~powershell
python -I -B -S scripts/deployment/backup/b2_field_run/build_v8.py --check
python -I -B -S scripts/deployment/backup/b2_field_run/test_v8.py -v
~~~
