---
version: 1.0
last_updated: 2026-12-23
project: ATS
owner: re
category: evidence-pack
status: stable
related_wi: WI-20261223-ATS-045
---

# Evidence Pack · WI-20261223-ATS-045

## Summary

On 2026-12-23 KST, re exercised the pinned PC TEST HOLD release against synthetic mail faults. The verification send runs inside registration. The payment receipt follows a committed purchase. [REQ006](../user/REQ-20261223-ATS-006.md) · [Handoff](WI-20261223-ATS-045-handoff.md)

## Scope and DoD

- [x] Connect the application, MySQL persistence, authenticated local SMTP, protected claims and the NHN Java classifier in one run per case.
- [x] Distinguish consumed reservations, actual submissions, later lookups, delivery status and application records.
- [x] Measure deadlines, replay refusal and the healthy control.
- [x] Correct Windows launcher selection and check both new archive extractions.

## Reference documents

Context per `.claude/config/context-injection-rules.json`, re [0], testing-qa [0, 1, 2]. Additional references include `docs/standards/evidence-pack-standard.md` and `docs/templates/eval-report-template.md`. No React source changes.

| Tier | Handoff inputs | Use |
|---|---|---|
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` | Local scope, tests, terminology and reporting |
| 1 | `docs/policies/{security-policy,quality-gates}.md`, `docs/architecture/system-design.md` | Isolation, evidence and independent review |
| 2 | [Entry](../../docs/index.md#current-decision-entry), [operations](../../docs/current-operations.md#mail-decision), REQ006 above, [REQ031](../user/REQ-20261220-ATS-031.md), [WI032](../user/WI-20261223-ATS-032-summary.md), WI024–031 packs, [held routes](../../scripts/validation/sales_held_operations.psv), [runbook](../../deploy/single-vps/runbooks/sales-readiness.md) | Existing local proof, PC limits and held operations |

The [December 22 package review](WI-20261222-ATS-024-evidence-pack.md) covered 111 NHN Python cases. Its separate trial cases were skipped there. [December 23 WI018](WI-20261223-ATS-018-evidence-pack.md) recorded 10 separate trial tests. [WI010](WI-20261223-ATS-010-evidence-pack.md) already exercised a successful Chrome checkout with both SMTP replies delayed by at least 13 seconds. WI045 adds faults at the worker and SMTP boundaries and checks the committed database across each interruption. Counts across these reports overlap.

## Evidence pointers

1. [TrialExchange.java](../../scripts/nhn_mail/test/TrialExchange.java) runs the unchanged pinned `Main.run` and `NhnClient` with an in-memory exchange. It constructs the 10-second HTTP request, enforces the auth-mail or mail path and a single outbound recipient, records only method and kind, and injects synthetic responses. No HTTP request leaves the worker. The 10-second HTTP timeout is a configuration assertion.
2. [trial_faults.py](../../scripts/nhn_mail/trial_faults.py#L43) compiles only this test exchange into the temporary worker directory. [Fixture entry](../../scripts/nhn_mail/trial_faults.py#L146) creates a new MySQL instance, two-unit synthetic SQLite reservation, local DPAPI state, random local SMTP password and the [offline payment provider](../../src/salesReleaseTest/java/com/atstudio/atstudio/config/SalesPcRehearsal.java). The [launcher](../../scripts/validation/sales_pc/rehearse.py#L160) refuses unexpected archive markers, ports and provider class. It extracts the JAR and adds the rehearsal class outside it. No Gradle build or installed release change.
3. [Failed signup](../../scripts/nhn_mail/trial_faults.py#L92) uses HTTP through the loopback edge. The checkout guard is then called directly with a dummy continuation. No real purchase is attempted. [Payment scenarios](../../scripts/nhn_mail/trial_faults.py#L180) use the pinned [Chrome script](../../scripts/validation/sales_pc/browser.cjs), with [longer waits for registration and approval](../../scripts/nhn_mail/trial.py#L106). They cover signup, link verification, login, quote, consent, mock authorization, success page and refusal of callback replay.
4. [Database checks](../../scripts/nhn_mail/trial_faults.py#L111) use independent SQL connections before and after review. [Relay proof](../../scripts/validation/sales_pc/pc_mail.py#L57) first requires a committed order and CLAIMED notice for the same owner. [Review](../../scripts/nhn_mail/trial_faults.py#L200) reopens state via a new PcMail instance, checks protected results, attempts restart, repeat reservation and duplicate relay input, and compares the exchange counter. It does not restart the application against the same database.

## Environment and reproduction

Windows, Python 3.14.3, MySQL 8.0.45, JDK 17.0.12, Node v24.14.0, Chrome and cached Playwright Core. The existing checked files identify this run.

| File | SHA-256 |
|---|---|
| `build/sales-pc-java/libs/ATStudio-0.0.1-SNAPSHOT-sales-release.jar` | `2ebbbb2b5ee5db1fe0ff8357c62035d4f5ae44dbf1118ac0c6e7d82e3d1fc98e` |
| `build/WI-20261222-ATS-010/dist/nhn-mail.jar` | `6eebdc7f39654f18c85f2b50976f781ab45e07062c56b7899bd40c71621e1beb` |
| `scripts/validation/sales_pc/browser.cjs` | `c7f59fb4c014a8b6b1d76c17c4242fbe5fd6f367de93203a09da3f1a905db877` |

Run from the repository root with the existing [worker distribution](../../scripts/nhn_mail/README.md), pinned PC JAR, pinned `frontend/dist-sales-pc-test`, local MySQL binaries, FFmpeg and cached dependencies. Reserve loopback ports 19125, 19412 and 19413 exclusively. Allow time before KST midnight. A single case name also works.

```powershell
$env:PLAYWRIGHT_MODULE = Join-Path $env:LOCALAPPDATA 'npm-cache/_npx/e41f203b7505f1fb/node_modules/playwright-core'
python -I -B scripts/nhn_mail/trial_faults.py signup-reject receipt-outage signup-duplicate receipt-lost signup-stall receipt-duplicate signup-ack-timeout receipt-ack-timeout fresh-sales-control
Push-Location scripts/nhn_mail
try {
    python -B -m unittest -q trial_test test_pc_candidate.PcTests.test_trial_delivery_holds_and_resolution test_pc_candidate.PcTests.test_checkout_stops_before_receipt_budget_is_exhausted test_pc_candidate.PcTests.test_trial_worker_deadline_rechecked_after_attempt test_pc_candidate.PcTests.test_trial_receipt_delay_before_worker_consumes_claim test_pc_candidate.PcTests.test_trial_receipt_lost_reply_and_restart test_pc_candidate.PcTests.test_trial_verification_matches_accepted_link_only
} finally { Pop-Location }
```

## Tests

The separate 16 unit cases passed in 1.094 s. These cover purchase ordering, contention, token and timing guards using synthetic dependencies. They are excluded from the integrated count.

| Integrated case | Worker result for affected message | Submit / lookup counts for entire case | Target relay / client journey in seconds |
|---|---|---|---|
| signup-reject | REJECTED, explicit -2001 | 1 / 0 | 5.24 / 5.85 |
| receipt-outage | UNKNOWN, simulated 503 | 2 / 2 | 5.60 / 17.28 |
| signup-duplicate | UNKNOWN, duplicate recipient rows | 1 / 1 | 5.08 / 5.82 |
| receipt-lost | UNKNOWN, worker success output discarded | 2 / 2 | 5.49 / 17.19 |
| signup-stall | UNKNOWN, 35 s worker stall | 1 / 2 | 20.08 / 20.90 |
| receipt-duplicate | UNKNOWN, duplicate recipient rows | 2 / 1 | 1.57 / 10.82 |
| signup-ack-timeout | ACCEPTED, SMTP reply delayed 48 s | 1 / 0 | 1.44 / 45.89 |
| receipt-ack-timeout | ACCEPTED, SMTP reply delayed 48 s | 2 / 0 | 1.24 / 51.10 |
| fresh-sales-control | ACCEPTED, healthy new trial | 2 / 0 | 1.20 / 6.55 |

Nine distinct cases passed across two execution stages. Relay time ends before the injected 48-second SMTP delay. Journey time covers failed registration or the browser flow, excluding fixture setup, manual lookups and teardown. The first four rows used the original launcher. The remaining five used a direct JDK path in the test fixture after the failure below. Tests used fresh databases, credentials and reservations. The control is independent of the earlier outages.

- All four signup faults returned 503, left two fixture users only, and left zero new consents, tokens, agreements, orders, payments, subscriptions and notices. Checkout admission failed. A late SMTP response may leave a link in an accepted message even though the registration was rolled back.
- In each of four receipt faults the application recorded one mock issue and one KRW 9,900 monthly charge. The order and payment stayed DONE, the agreement and subscription ACTIVE and the notice UNKNOWN, including when the worker had already accepted it. No refunds, downloads or repeated charges occurred. The healthy control matched the order and ACCEPTED notice against the browser journey.
- Each case retained one two-unit reservation. Explicit rejection refused lookup. Ambiguous cases with a retained request ID got one synthetic SST2 observation. The others got SST7 then SST2. Manual lookup preserved the initial UNKNOWN and created no acceptance marker. No duplicate SMTP message, trial restart or second reservation was admitted. The counter registered no automatic lookup or extra submission. Each temporary fixture closed the three listeners and discarded its synthetic data.

## Deadline failure and correction

1. The initial signup-stall integration failed its 19–30 second relay bound. The original assertion did not log duration. A minimal relay reproduction first refused a nonempty state directory because the test counter was created there too early. Creating the counter after initialization isolated the timeout. With a 35-second stall, the PATH-resolved Oracle `javapath` shim launched a child JVM. Killing the shim at 20 seconds left the child holding the pipe. One simulated POST returned after 40.15 seconds. Using the JDK executable directly reduced this to 20.09 seconds. The two deliberate SMTP delays separately caused expected peer disconnects (Windows 10053) after the 45-second read. The fixture now identifies such late peer closes explicitly.
2. [Shared bridge](../../scripts/nhn_mail/nhn_bridge.py#L30) checks the Windows JDK 17 release, JVM layout and direct launcher markers at provisioning and before execution. [Offline launcher](../../scripts/nhn_mail/offline_bridge.py) checks both executables and selects an explicit `JAVA_HOME` or the PC JDK location. PATH selection remains for other systems. No patch-level or per-machine hash restriction was added. The [wrapper test](../../scripts/nhn_mail/test_nhn_bridge.py#L25) initially reproduced wrapper selection. A missing subprocess import in the new timing test was fixed. Both focused cases passed, including a three-second limit on a 15-second Java stall. Repeating the minimal 35-second stall with the shared correction again returned after 20.09 seconds with a single POST. The 20-second budget excludes scheduling and teardown overhead. It is not a hard wall-clock guarantee.
3. [Kit builder](../../scripts/nhn_mail/package_kits.py#L12) preserves the WI010 worker. [Windows prerequisites](../../scripts/nhn_mail/README.md#windows-launcher), [PC guide](../../scripts/nhn_mail/PC.md) and [kit guide](../../scripts/nhn_mail/package.md) document the new baseline. The following commands passed. The 113 includes the earlier 111 cases and the two new regressions. Six of the 16 targeted unit cases above overlap.

```powershell
python -B -m unittest discover -s scripts/nhn_mail -p 'test_*.py' -q
python -B scripts/nhn_mail/trial_test.py
python -ISB scripts/nhn_mail/package_kits.py
Get-FileHash build/WI-20261222-ATS-018/*.zip,build/WI-20261223-ATS-045/*.zip
```

The 113 tests passed in 41.825 s. The separate 10 trial tests also passed in 0.106 s. They repeat the trial tests from the earlier 16. In a separate check, regenerated bytes matched both new files. The only entries changed from WI018 were `nhn_bridge.py`, `offline_bridge.py` and `offline-manifest.json`. Verified 14 PC and 16 VPS manifest entries, extracted each into a separate temporary directory and ran `python -ISB scripts/nhn_mail/package_runner.py` from each root. PC returned two synthetic UNKNOWN backup observations and two ACCEPTED alerts. VPS returned ACCEPTED for the member and probe with three reservations and B2 ownership. These are in-memory simulations only.

| ZIP under build | SHA-256 |
|---|---|
| WI-20261223-ATS-045/PC.zip | `543a27ac7b7e320e2afb9bbf2922bef79be350e774329db073963da8cffe4b8f` |
| WI-20261223-ATS-045/VPS.zip | `dff96f0e0155bbd3804a2d8481d2d1e9f5efb417d9ce9b034bfffdbb8a0900e4` |
| WI-20261222-ATS-018/PC.zip, unchanged | `e91ab5b9ca1c0a613d7b11f7bcf02e1fbbe2988bd79b0d863bb78d4f8cab3e8b` |
| WI-20261222-ATS-018/VPS.zip, unchanged | `95099e4c1822be267ee86f5713a5b9a534f535b94101bdb5f0cec789eb96325d` |

## Final integrated rerun

With the shared Windows launcher correction and the same Playwright setting, ran `python -I -B scripts/nhn_mail/trial_faults.py signup-ack-timeout signup-stall` in a new process. Both cases passed. These reruns are part of the nine cases above. The remaining seven were not rerun with the final shared launcher during WI045.

- The 48-second SMTP delay produced worker ACCEPTED in 1.26 s, HTTP 503 at 45.72 s and a closed peer. A [GET with the exact captured link token](../../scripts/nhn_mail/trial_faults.py#L187) returned HTTP 403 at the PC edge. No user, consent or token was added. There was one synthetic POST. An accepted link can therefore be unusable. Reconcile the attempt and check persisted registration before considering any new signup under separate trial authorization.
- The worker stall produced UNKNOWN in 20.06 s and HTTP 503 at 20.65 s. One synthetic POST and two manual GETs were recorded. No duplicate was admitted. Listener counts returned to zero on all three ports. The final jar hashes remained as listed above. Relative link targets in the two WI documents and three guides resolved.

## Risks and rollback

The fixture uses a single approved synthetic identity and in-memory provider responses. No enrollment, provider network, inbox, real charge, operating data, monitoring job, external delivery or production behavior is established. The PC trial is single-use. Keep any real claim and transaction evidence for reconciliation. A later lookup cannot authorize another send or payment.

To withdraw WI045, retire the new review archives and standalone test launcher. Restore only the WI045 edits to the shared and offline bridge, kit builder, regression tests and guides as a unit. Keep all prior binaries, pins, ledgers and historical reports. Do not resume the old wrapper path for any send. Independent review belongs to WI049 after WI046. [User summary](../user/WI-20261223-ATS-045-summary.md)
