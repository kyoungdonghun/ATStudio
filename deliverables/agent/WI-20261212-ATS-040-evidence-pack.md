# Evidence Pack · WI-20261212-ATS-040

2026-12-12 KST · RE on Windows Python 3.14.3 · main `0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81` with pre-existing shared changes. [Handoff](WI-20261212-ATS-040-handoff.md) · [REQ008](../user/REQ-20261212-ATS-008.md) · [Korean summary](../user/WI-20261212-ATS-040-summary.md)

## Result and scope

- [x] Prefer 23:00 KST for a trial with evening PC availability. Same-day signing remains possible, as does a 23:35 first check. Midnight fails the present signing contract. The unchanged 03:00 candidate remains feasible if the independently hosted witness is available in its earlier window.
- [x] Tested the timing rules using isolated in-memory derivatives only. No packages, defaults, credentials, scheduled tasks, power settings, signing service, live data, Git index, provider, application or host changed. No deployable 23:00 candidate was generated.
- [x] Added this report, the user summary, the ignored local [test harness](../../build/WI-20261212-ATS-040/test_timing.py) and the scoped REQ008 completion record after [WI039](WI-20261212-ATS-039-evidence-pack.md) closed.

## References and injection

The handoff used .claude/config/context-injection-rules.json, re, required tier 0.

| Tier | Inputs and purpose |
| --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md for scope, tests and documentation |
| 1 | docs/policies/{security-policy,quality-gates}.md for isolation and approval |
| 2 | docs/index.md, REQ008, WI-20261212-ATS-{001,020,021,024,028,029,030,031,032,033,034,035} and scripts/deployment/backup/{b2_native,b2_rehearsal,successor,daily_native} for baseline constraints. WI036–039 handoffs, WI036 ZIP, b2_cutover, b2_pc and Spring scheduler sources for clock comparisons |

## Artifact identity and reproduction

| File | SHA-256 |
| --- | --- |
| [Harness](../../build/WI-20261212-ATS-040/test_timing.py) | `852e91ef50c02c2910418976f3078d1069a9c793651a4355da1d6fee204e089d` |
| [WI036 ZIP](../../build/WI-20261212-ATS-036/b2-daily.zip) | `4e77edeeb526595852f04a57c2a695a18a208262dc4769a7219adc49aced1cb4` |
| [WI038 adapter](../../scripts/deployment/backup/b2_pc/adapter.py) | `211dbea2b37f4adce3c8eebc0e6594e9f43f7f21a65a4aaa2851f1ad0bfa8804` |
| [Independent signer](../../scripts/deployment/backup/b2_native/b2_witness.py) | `37a3d9f1548729c6470ea42c91ed47aa62d29d6982997b9d17d1c0afdf4d052b` |
| [Poll loop](../../scripts/deployment/backup/daily_windows.py) | `8aa6ac67cc03b1cb2912fc15c602b8ef99e944fc2dac1879c8667d9878784181` |
| [Packet fixture](../../scripts/deployment/backup/b2_pc/test_adapter.py) | `d5262bd753900497f59ba019e5d11d2f6c7e52b363b5319d6671ab1d7ebeb357` |

```powershell
python -I -B -m unittest discover -s build/WI-20261212-ATS-040 -p test_timing.py -v
```

11 of 11 passed in 1.161 seconds, zero skips. Earlier eight- and ten-case runs passed before expansion. An initial source inventory looked for the independent signer in the worker ZIP and found it absent. The external source was pinned separately. A PowerShell brace glob was replaced with explicit include filters.

The harness checked the five immutable inputs before loading and after each test. It changed exact timing literals in memory for synthetic dates December 29 through January 4. It exercised real policy generation, dispatch windows, calendar rendering, storage grace, cutover attempt time, witness issuance and age, WI036 payload projection, WI038 validation and the poll loop with private in-memory SQLite fixtures. It mocked signing, witness storage, ledger contents, prior baseline approval and network replies. Socket creation, process launch and private enrollment were blocked. The date gate advanced only to deliberate cost-authorization rejection. No valid operating authorization was created.

## Observations

| KST case | Signing interval | Start interval | Release before | Publish by | First PC check |
| --- | --- | --- | --- | --- | --- |
| Current | [02:51, 03:00) | [03:00, 03:01) | 03:29 | 03:30 | 03:35 |
| Evening | [22:51, 23:00) | [23:00, 23:01) | 23:29 | 23:30 | 23:35 |
| Midnight comparison | Previous day [23:51, 00:00), rejected | [00:00, 00:01) | 00:29 | 00:30 | 00:35 if signing were redesigned |

- The evening signer accepted 22:51:00 and 22:59:59. Early issuance, completion across 23:00 and an off-date signature failed. At 23:30 the earliest signature was 2,340 seconds old, leaving 60 seconds under the 2,400-second age cap. The age check rejected 23:31:01. The stricter publication deadline still applied.
- The timer rendered seven nonpersistent dates. The dispatcher rejected a one-minute delay and day eight. The seventh-date policy expired at 23:29 and the authority time gate required 23:30. The release and publication probes accepted 23:28:59 and 23:30:00, respectively, and rejected 23:29:00 release or 23:30:01 publication.
- Seven receipts in each of the 03:00 and 23:00 cases verified at the first due second with no early read. A signed morning result could not satisfy the evening slot. A timely evening receipt remained readable at midnight and six subsequent receipts could be accepted together later. A signed late publication failed even after delayed polling. Missing at 23:35 allowed a retry at 00:35, with the original local alert retained. [Poll behavior](../../scripts/deployment/backup/daily_windows.py#L113) permits at most eight observations per eligible date. The caller still has to run it.
- If a separate signer successfully covers the morning, reading a valid morning receipt at 23:00 adds 19 hours 25 minutes after the first possible check. If the PC also hosts the signer, it must be online for pre-start issuance and handoff. Late polling cannot replace a missed backup. MA observed AC sleep and hibernation timeouts of zero at 22:53 KST and a local QEMU executable matching WI035. These do not establish guest uptime, clock alignment, signing isolation, connectivity, handoff or alert delivery.
- Midnight issuance falls on the prior date. The first day fails the signer's authorized date range, and the verifier requires the same calendar date. [SubscriptionScheduler](../../src/main/java/com/atstudio/atstudio/service/SubscriptionScheduler.java#L64) includes 00:00 renewal, 00:10 order expiry and 00:30 subscription expiry in the default payment zone. [Renewal reminders](../../src/main/java/com/atstudio/atstudio/service/RenewalNoticeScheduler.java#L15) and [pricing consent](../../src/main/java/com/atstudio/atstudio/service/PricingConsentService.java#L138) can still run at minutes 05 and 10 each hour. The B2 target expects background tasks and billing mail enabled. Check effective configuration, eligible work and actual load separately.

## Sizing limits and rollback

The [B1 observations](WI-20261212-ATS-001-evidence-pack.md) span 16m40s to 23m22s from scheduled start to publication. At 22:54 KST MA applied WI036's estimate function to the observed 424 B1 files (10,332,046,125 bytes) plus an assumed 153 WI020 release files (71,866,195 bytes). The 577-file, 10,403,912,320-byte scenario projected 1,486 seconds against 1,650 allowed, and 1,396,087,680 bytes below the 11.8-billion source ceiling. This is a calculation under assumed inputs. Evening performance, actual B2 duration and billing remain unknown.

Withhold the test harness for rollback. The WI036 ZIP and WI038 adapter still use morning defaults. Before an evening release, align and re-pin b2_units, online_scheduled_dispatch, b2_checks, b2_observe, b1_cutover.check_attempt, the separate signer, the PC adapter, actual task registration and calendar checks. Reconcile any use of daily_receipt.window separately, as the B2 issuer imports only TARGET and trusted from that legacy helper. Use fresh bindings, rehearse the isolated Linux signer and secure ledger transfer, and retest a complete package before any scheduling decision.
