---
version: 1.0
last_updated: 2026-12-13
project: ATS
owner: re
category: evidence-pack
status: stable
related_wi: WI-20261213-ATS-026
dependencies:
  - path: WI-20261213-ATS-026-handoff.md
    reason: Scope and acceptance criteria
---

# WI-20261213-ATS-026 returning subscriber evidence

## Change Summary

The local B2 candidate exceeded both tested playlist limits after expiry and a fresh SUBSCRIBE by the same account. **Capacity check failed.** The eight characterization tests passed because they assert the observed defect as well as the controls.

## Scope and DoD

- [x] Checked first purchase, absent lists, retained default, renamed list, full capacities, source conflict, declined charge and same-order replay with an in-memory H2 JPA slice on 2026-12-13 KST.
- [x] Retained previous evidence, release, production source and original test sources. Only this report, `deliverables/user/WI-20261213-ATS-026-summary.md` and scratch files under `build/WI-20261213-ATS-026/` were added.

## Reference documents

Injected pointers per WI026 handoff and `.claude/config/context-injection-rules.json` for re, testing.

| Tier | Reference | Purpose |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | JPA tests, scope and reporting |
| 1 | docs/policies/{security-policy,quality-gates}.md | Local controls and evidence |
| 2 | docs/index.md, docs/standards/evidence-pack-standard.md, deliverables/user/REQ-20261213-ATS-004.md, WI-20261212-ATS-020 and WI-20261213-ATS-021 evidence | Candidate and previous checks |
| 2 | docs/SR/SR-72.md:16–19, docs/design/usecase/sound-playlist.md:30,95–96, WI-20260823-ATS-003 evidence:19, src/main/resources/seed.sql:17–22 | Subscription default and plan limits |

## Pointers and reproduction

Working tree on main at 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 with pre-existing edits. WI020 candidate JAR SHA-256 `ba55fa39ef11404673ce8e7d9067e807206e58d029fd10c8efde86ad8d8e9f75`. All 751 freshly compiled main classes and the B2 marker matched its entries byte for byte.

The staged copy of `src/test/java/com/atstudio/atstudio/service/BillingAgreementCommandIntegrationTestSupport.java:70` replaces the PlaylistService mock with the real Spring service and repositories. `PaymentReturningSubscriberIntegrationTest.java` supplies the expired subscription, previous payment and preparation helpers. Staged cases use 3 or 10 slots and the existing synthetic provider. Trial eligibility, pilot mode, crypto, email, receipt, image and storage collaborators are mocked. This isolates the transaction from enrollment and external systems.

From the **pre-fix source snapshot** run `python build/WI-20261213-ATS-026/run.py b` using a fresh output name. The script selects only the staged tests with `gradlew.bat --offline --max-workers=2 -Pb2Test=true test --tests *PaymentReturningSubscriberIntegrationTest`, a private project cache, init script and working directory. Execution used suffix `a`. Under the WI build directory the local evidence is `a/gradle.log`, `a/g/test-results/test/TEST-com.atstudio.atstudio.service.PaymentReturningSubscriberIntegrationTest.xml` and `a/src/`. Keep fixture logs local.

| SHA-256 input | Digest |
|---|---|
| run.py | 2d776f685e2f244fc778a0b5d893743e3692769d229b3f101ea47907a580e0f3 |
| cases.txt | 4215015355bcb02258fce49439965c3fa49a762d73fd7701b0c094345bd5be63 |
| PaymentReturningSubscriberIntegrationTest.java | fa8d10823d7fe6b3b26aa01524dd77f09408857012b8caecc32f0691f7cccd00 |
| BillingAgreementCommandIntegrationTestSupport.java | dbd3a9e91b08280ba8ec639bd9e4c2e334396e2ca7fad813430618f971c70437 |
| PlaylistService.java | f40f25194a114fd0c79db3b8d8b338d8f3f1337c1522535bc28618dac6967b20 |
| PaymentCommandTransactionService.java | fad6f984f55cc5aac55a4320f1f50025bc3ae91276fab039ff04d9af35dd671c |

## Results

Offline Gradle succeeded in 36 seconds, eight tests, zero failures, errors or skips. First execution succeeded.

| Scenario | Before → after | Observed result |
|---|---|---|
| First purchase | 0 → 1 | One default |
| Returning with no list | 0 → 1 | One default |
| Returning with original default | 1 → 2 | Duplicate title |
| Returning with renamed list | 1 → 2 | Added default |
| Full, limit 3 | 3 → 4 | Overflow |
| Full, limit 10 | 10 → 11 | Overflow |
| Source conflict | 3 → 3 | Rejected before provider charge |
| Declined synthetic charge | 3 → 3 | Failed order |

Every successful case included a second confirmation of the same order. Counts remained stable on replay and the fake provider received one charge. Existing playlist IDs, titles, memberships and track order survived. Manual creation after overflow raised PLAYLIST_LIMIT_EXCEEDED.

`src/main/java/com/atstudio/atstudio/service/PaymentCommandTransactionService.java:554–617` returns for DONE orders but calls createDefaultPlaylist after starting a new term on the retained subscription. `PlaylistService.java:294–300` inserts without the count condition used by manual creation at lines 55–57. SR-72 allows renaming and specifies an initial usable list at subscription completion. It does not specify how to treat retained lists on a later purchase. Exceeding the documented capacity is a confirmed defect.

## Risk and rollback

Hold the returning-account capacity check. Preserve existing active lists and seed only an empty library in a separate corrective WI. No data repair or product rollback is necessary for this diagnostic. No deployment, MySQL, real accounts, mail, provider, automatic renewal or concurrency test occurred.
