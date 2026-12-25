# Evidence Pack · WI-20261225-ATS-003

2026-12-25 KST · qa-integ · [Handoff](WI-20261225-ATS-003-handoff.md) · [REQ](../user/REQ-20261225-ATS-001.md) · Blocks WI006.

## Summary and scope

- [x] Rebuild the integrated sales candidate on main 7ab758e3d361ba9380b05c51128b60ada5eca813 with the specific repair below. Preserve old artifacts and all other worktree changes.
- [x] Reproduce and correct authenticated attachment completion. Exercise Windows loopback, mixed reads, upload, denial, safe HOLD and return using synthetic fixtures.
- [x] Prepare an independently pinned disposable Linux package. MA ran the isolated VPS trial and confirmed cleanup.
- [ ] Representative production traffic, real client acceptance, previous-release or database rollback, SLA targets and provider integration remain open.

## References

Handoff injection under .claude/config/context-injection-rules.json, qa-integ tiers 0 and 1 plus the assigned task context.

| Tier | Documents and purpose |
| --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md for scope, code and evidence |
| 1 | docs/policies/{security-policy,quality-gates}.md for access and validation boundaries |
| 2 | docs/index.md, docs/current-operations.md, REQ above, [roadmap comparison](../user/WI-20261223-ATS-069-summary.md), [earlier Linux scope](WI-20261220-ATS-046-evidence-pack.md), [earlier Windows scope](WI-20261223-ATS-028-evidence-pack.md), scripts/sales_isolation, scripts/validation, deploy/single-vps/runbooks/sales-readiness.md |

## Defect and correction

The initial JAR 4baccbe4bb0d19a99cc9a263a8ae34313f3db9cf81d3a84d5b9a88ceadd78779, bundle 31442be7ea54abbf04f00d847285734edce0e14cd815a48febdcd5c97883b530, was rejected. An authorized question attachment GET returned 200 and 13,631,488 bytes before dropping the chunked message terminator. A dedicated 32 KiB reproduction logged AuthorizationDeniedException after response commit. The JWT filter normally runs on the first dispatch. The private stream's async completion needed the same authenticated principal.

- [JwtAuthenticationFilter.java](../../src/main/java/com/atstudio/atstudio/security/JwtAuthenticationFilter.java#L121) now saves the verified context on this request for GET question attachments and company-certification documents, the two protected StreamingResponseBody handlers. Spring authorization and resource ownership checks still run. No shared session, blanket async permission, deployment or route expansion. The change affects non-B2 rebuilds. The B2 marker excludes the new logic.
- [JwtAuthenticationFilterTest.java](../../src/test/java/com/atstudio/atstudio/security/JwtAuthenticationFilterTest.java#L98) adds six cases for same-request recovery, context path, retained authorities, unrelated paths, POST and expired credentials. QuestionServiceTest also denies a different ordinary member for another member's private attachment.
- The actual Windows 32 KiB repeat completed with exact bytes, 18 mixed GETs and no captured exception marker. Only that focused trial screened application logs. Full trials check framing and bytes.

## Commands, identity and reproducibility

Local transient artifacts use W = build/WI-20261225-ATS-003. The source for reproducing the workload is under [scripts/validation/integrated_13r](../../scripts/validation/integrated_13r/). No existing release pin was updated. Windows had no usable WSL distribution or Docker/Podman executable.

1. Copy frontend/src, sales-integrated, tsconfig.json, package.json, vite.config.ts, vite-env.d.ts and the adjacent integrated-routes.txt into a separate tree in W. Temporarily link only installed node_modules. With ATS_SALES_RELEASE_ID set to ats-local-13r-20261220, run npm run build:sales-integrated from that copy. TypeScript and Vite passed, 158 web files. The temporary junction was removed.
2. Run from the repository root with the same release ID. The WI-specific Gradle init script redirects both the build and bootJar destination and limits the test environment.

~~~powershell
$w = 'build/WI-20261225-ATS-003'
$env:ATS_SALES_RELEASE_ID = 'ats-local-13r-20261220'
.\gradlew.bat --offline --max-workers=2 -I scripts/validation/integrated_13r/isolated.gradle -PsalesRelease=true prepareSalesRelease test --tests "*IntegratedRoutes*" --tests "*IntegratedAttachmentPolicy*" --tests "*RestrictedSales*" --tests "*JwtAuthenticationFilterTest" --tests "*QuestionServiceTest" --tests "*CompanyCertificationServiceTest" --project-cache-dir $w/gradle-cache
python -B scripts/deployment/test_sales_integrated.py
~~~

3. The initial route/policy selection passed 23 cases before the wire failure. The corrected selection passed 110 JUnit cases, zero skipped, errors or failures across 18 XML suites in repair/test-results/test. The ten offline proxy contract checks passed. The retained isolated.gradle is the trial repair.gradle with trailing blank lines trimmed. These counts overlap. The tests alone do not prove transport completion.
4. Use scripts/deployment/sales_integrated.py assemble(output,jar,web) pointing at W/dist, W/repair/libs/*-sales-release.jar and W/frontend/dist-sales-integrated. The verified manifest covers 125 proxied routes, 46 holds and five separate exclusions. The 13r identifier is fixed in this sales mode. Compare hashes because the identifier is reused. This is separate from the pricing 18 and PC 15 trials.
5. With exclusive local 18083 and disposable MySQL, run python -B -u W/reprofix.py then python -B -u W/localfix.py. Windows helper scripts are WI-local. The original launcher used a Java wrapper with a different PID. The ownership guard stopped it before any HTTP tests. Verified exact parent, child and WI JAR before stopping the surviving child and deleting its empty private folder. Subsequent attempts used the JDK 17 executable directly, with fresh isolated MySQL 8.0 data each time. See local-1.log, local-2.log, repro.log, reprofix.log, localfix.log.
6. The trial used python -B W/pack13fix.py to verify and assemble the separate guest and check the extracted SHA inventory offline. It reuses WI045 preflight and fixture safeguards, current sales migration logic with the dedicated release ID, synthetic silence, inert users and embedded SQL. The native controller is prepared by python -B W/controller.py followed by the ZIP digest argument. It pins 172 entries, 72,321,127 bytes by digest, and uses a distinct ats13r- prefix. It inherits all WI045 environment and service checks. No remote authority follows from these commands.

| Verified component | SHA-256 |
| --- | --- |
| Corrected JAR | 65f4de7840b6956e7173df53111813de219f275e8287ed69aa85d21b4cd74805 |
| Integrated manifest | 40e6d829016c1d7edb95c38a0e0432c6d5c6aed23b94441aef60c3737a980e87 |
| nginx configuration | e018c02fe53f1267124d6db80d04f471e83af057b628215838c41b6c56b1c2b9 |
| ZIP named by digest | 90d4188fba46651091e4e42ffb9f22b261cec1f38bf3d32d2d1a0be28cf0a275 |
| host-90d4188fba.py | 98a727528c2788cde2b5ea4e9716b630c2169ce159d20631f261e42f3e68a1ec |

### Retained reproduction helpers

After steps 1–2 in a clean, isolated build workspace, run the following from the repository root.

~~~powershell
python -I -B scripts/validation/integrated_13r/prepare.py
~~~

This command reproduced the exact guest SHA-256 offline and checks the specific build, all SQL pins, the 172 entries and CRC. It cannot start a service. A different binary, line-ending conversion, migration source or dependency version may stop reconstruction. Preserve the original pins. [load.py](../../scripts/validation/integrated_13r/load.py) is byte-identical after LF normalization to the workload in the guest.

For an authorized local rehearsal only, python -I -B scripts/validation/integrated_13r/windows.py --rehearse uses the pinned guest's workload, fixture provisioning and SQL in place of build-local copies. The retained wrapper's argument rejection, imports, package identity, Java pin, SQL, projection and workload parity passed offline. The full Windows receipt below belongs to the original localfix.py run. No second live trial was made solely for that wrapper. External host control remains with MA.

## Windows measurements and assertions

The direct application trial passed with temporary data and listener cleanup. Initial, HOLD and return listeners took 21.659, 0.367 and 15.796 seconds. No Windows nginx claim. Windows timings include other local work.

- Two verified users, one administrator and one ordinary member. A six-attachment POST returned 413 with zero questions. A member's 13 MiB private attachment POST ran concurrently with catalog and administrative order reads. The multipart body was 13,632,011 bytes. Exactly 13,631,488 attachment bytes reached the administrator before HOLD and the owner after return. The other private ticket was created by the administrator. The ordinary member received 403 for it. Unauthenticated access returned 401.
- The staged 65,536-byte private company document matched exactly for the administrator with a corresponding grant audit row on each boot. The member received 403 and anonymous access received 401. No real certification submission or review occurred. The member also received 403 for administrative orders.
- Each wave issued six parallel GETs for member and admin plans, empty admin orders, Demo search, private ticket metadata and a byte-range stream. The 72 exact HTTP 206 responses sampled beginning, middle and end for 768,000 bytes included in the body totals. Latencies are nearest-rank request-through-body times. The 5-second per-read check is an exercise guard, not an agreed service target.

| Windows direct | GETs | Body bytes | Elapsed s | p50 / p95 / max ms |
| --- | ---: | ---: | ---: | ---: |
| 12 waves | 72 | 176,864 | 1.520 | 35.09 / 52.25 / 105.44 |
| 60 paced waves | 360 | 884,320 | 60.023 | 25.50 / 40.63 / 55.60 |

The intervening default HOLD process had matching release ID, no integrated response label and 503 for orders. The same JAR then resumed integrated mode against the same private database and files. Both logouts cleared refresh state. Orders, subscription payments, billing agreements and unfinished storage mutations remained empty.

## Linux measurements and cleanup

MA reported the following on 2026-12-25 KST from the isolated Linux VPS with nginx 1.24, private MySQL, Java 17 and the 90d4188fba archive. An initial controller transport attempt failed shell quoting before execution. MA checked that no trial residue existed, then used a pinned source-plus-ZIP stdin transport. The supervised run reported ISOLATED with 3,053 MiB available and 66,072 MiB temporary disk, validated nginx and the synthetic projection, and passed the same role, attachment, audit, body, logout and financial checks. Through nginx the release identity matched, stale and missing version writes returned 403, and raw audio paths and both roles' original download requests returned 404. The default HOLD process lacked an integrated identity label and returned 503 for orders. The integrated return retained the same 13 MiB attachment.

| Linux through nginx | GETs | Body bytes | Elapsed s | p50 / p95 / max ms |
| --- | ---: | ---: | ---: | ---: |
| 12 waves | 72 | 176,864 | 1.553 | 61.47 / 104.48 / 136.02 |
| 60 paced waves | 360 | 884,320 | 60.005 | 42.49 / 57.83 / 93.15 |

Initial, HOLD and return listeners took 12.746, 0.410 and 13.914 seconds. MA reported RESULT 0 in 109.09 seconds, peak sampled cgroup use 1,529,761,792 bytes and CLEAN. Postcheck found no trial staging, work, locks, cgroup or listeners on 18083/18084. App, DB and nginx PIDs and timer hashes were unchanged. MA's separate pilot check returned 405 on HEAD and 403 on GET for original download. The local agent had no VPS access.

## Risks and rollback

Two identities and one track limit extrapolation. The measured requests exclude transport overhead and the separate attachment transfers. This exercise does not measure payment writes, provider behavior, saturation, full media playback, independent restoration, a production switch or rollback to an older binary. No deployment, B2 settings, schedules, provider data or previous evidence was changed. To withdraw the repair, reverse only the two WI003 Java hunks and retain the failed-transfer evidence. Withdrawing it reintroduces the observed failure. Retire generated trials only after retaining the evidence needed for review. Keep original delivery and commercial opening closed.
