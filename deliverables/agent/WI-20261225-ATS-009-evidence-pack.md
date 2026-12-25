# Evidence Pack · WI-20261225-ATS-009

## Summary

2026-12-25 KST · cr · Windows local review of WI008. A changed approval was ignored at simulated application launch. Keep external entry closed. Two Java test inputs are outside the measured set.

## Scope and completion

- [x] Compare the staged release, actual signup and checkout code, browser exercise, operator and shutdown behavior.
- [x] Reproduce the late review mismatch with synthetic values and a mocked process boundary. Report test coverage limits to WI011.
- [x] Preserve historical evidence and approvals. Only this evidence file was added by WI009. No private inputs or state, listeners, provider calls, Git writes, backup changes or charges.

## Reference documents

[Handoff](WI-20261225-ATS-009-handoff.md) · cr · functional review · required tiers 0 and 1 · `.claude/config/context-injection-rules.json`.

| Tier | Injected context | Use |
| --- | --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope, review and evidence requirements |
| 1 | docs/policies/{security-policy,quality-gates}.md | Private inputs and offline verification limits |
| 2 | [Operations](../../docs/current-operations.md), [REQ](../user/REQ-20261225-ATS-003.md), [WI008](WI-20261225-ATS-008-evidence-pack.md), [runbook](../../scripts/nhn_mail/PC-LAUNCHER.md), [launcher](../../scripts/nhn_mail/pc_launcher.py), [PC validation](../../scripts/validation/sales_pc) | Approved sequence, test identity and actual lifecycle |

## Evidence pointers and findings before repair

1. **High · changed approval at application start.** In `scripts/nhn_mail/pc_launcher.py:202–225,238–263` the launcher initially compares the reviewed enrollment, reserves the state and units, and initializes MySQL. At lines 159–160 the non-fixture application reads the review again but discards its value. A changed record can therefore reach process launch with the earlier inputs. The current `external_review()` always raises at line 152. The defect is latent until a reader is supplied. Require the same approved enrollment, current day and reviewed measurement at application start, before copying or launching the JAR. Preserve any consumed claim if review fails.
2. **Test evidence gap.** The measured browser script matches `trial.py:24,106–125`. The test also compiles `src/salesReleaseTest/java/com/atstudio/atstudio/config/SalesPcRehearsal.java` via `scripts/validation/sales_pc/rehearse.py:131–141` and `scripts/nhn_mail/test/OfflineBridge.java` via `scripts/nhn_mail/offline_bridge.py:18–27`. Neither Java file nor `test_pc_launcher.py` belongs to `pc_launcher.FILES`. A different simulation could report the same public fingerprint. Bind the synthetic inputs separately or include them in the reviewed test manifest and check before compilation. WI008 Java source hashes in the order above were `34c267bf0499c913af4c78195e78cf70ea11b2fbb4be06f5fd725e4873e67b57` and `ac9e362631c6f75a26f177acee753b9a0ce788054be01fda0176a1f21d83ef37`. Test script hash was `f2afa87aac9f5af5571fdfc3dda17ceafc1b30528caef6c8617cb29175364242`.
3. **Completion and retention.** `src/salesRelease/java/com/atstudio/atstudio/config/SalesPcTest.java:46–51` and `frontend/src/salesRelease/pcTest.ts:13–14` promise cleanup after comparison. The launcher at lines 270–272 intentionally retains both the database and protected records after writing the match marker. Under `pc_operator.py:95–102` this still counts as consumed and pending review. Before enrollment, document how authorized disposition will be confirmed against that notice. Keep comparison and disposal statuses separate. Do not delete evidence during this review. The bounded order entry in `pc_operator.py:224–251` is followed by an unbounded final confirmation at line 261 while the database remains open. The browser and relay have already stopped at this point. Include the final confirmation in the bounded lifecycle if unattended shutdown is required.

## Commands and tests

- `git branch --show-current`, `git rev-parse HEAD`, `git status --short` showed main at `afb433e34ebea67ddfdf62ff10001be7868d4d8e`, untracked launcher files and unrelated changes. `Get-FileHash scripts/nhn_mail/pc_launcher.py` matched WI008 at `a9e47cef0ebeb8dd47d24ae90964efd5914b4859427cd6e716bbfcbffd717219`.
- `python -I -S -B scripts/nhn_mail/pc_launcher.py --fingerprint` returned `0ad8c831f0c1d3eb97b4305481975e57607006f7da7b237c45f8d16e657068d8`. An inline `python -I -S -B -` check counted 32 files plus Java, verified all four worker hashes and the four served assets, and called `rehearse.package()` with only its ROOT set to the WI008 build. It matched the fixed archive SHA-256 `54bb69d5a4046e73866f8fef63b98394c7851bdae4ce39eedef0011ab78cf14b` and 1,018 ZIP files. MA separately reported an offline rebuild from the same commit with the identical SHA-256 and entry contents. WI009 did not rebuild.
- With the opt-in variable unset, `python -I -S -B scripts/nhn_mail/test_pc_launcher.py -v` passed 8 unit checks in 0.216 s and skipped 2 fixed-port integrations. No such integration was started here.
- **Negative reproduction** using inline isolated Python. Construct two synthetic frozen enrollments with the same recipient and day. In the second, change the fingerprint, set sender verification false and incremental cost to 1. Return this second record and a mock provisioner from the review read in `application()`. Use generated TEST-format fixture keys and matching hashes, a temporary database folder, mock `run_state`, `db.validate`, `_listeners` and `db_env`, and make `subprocess.Popen` raise a sentinel before starting anything. The review was read once, the JAR was copied and the process mock was reached once. Expected refusal before either operation. Temporary files were discarded.

## Coverage, risks and rollback

`SalesPcAccess.java:121–128,181–208` checks account, adult declaration and consent. `scripts/nhn_mail/trial.py:27–80` and launcher lines 114–124 bind the exact used verification token and designated participant to three ordered checkout transitions. `scripts/validation/sales_pc/browser.cjs:65–87,99–153` supplies the simulated SDK, asserts a single KRW 9,900 order and checks callback replay refusal. The standalone test at `test_pc_launcher.py:152–177` only checks capabilities and empty tables. The Chrome exercise at lines 179–216 uses the substituted billing provider, offline mail transport and simulated acknowledgment. These tests establish no real SDK, merchant, recipient or inbox result.

WI009 changed no executable. Preserve the reviewed versions and any prior evidence. WI011 follows WI009 and WI010. Test the corrected approval refusal and synthetic source checks before the separate WI012 rehearsal. No retry of an uncertain external effect is authorized.
