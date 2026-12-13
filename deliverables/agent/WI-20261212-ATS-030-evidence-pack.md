# WI-20261212-ATS-030 · B2 receipt review

2026-12-12 KST · qa-integ · Windows Python 3.14.3 · main 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 plus existing shared workspace changes

## Summary and scope

- [x] Reproduced receipt and ledger discrepancies from [WI027](WI-20261212-ATS-027-evidence-pack.md). Bound the original PC bytes to the private release and dispatch records, checked the archived inputs, strengthened HOLD checks and revalidated before publication.
- [x] Ran positive, interrupted, replay and tampering cases against temporary ledgers and an in-memory PC receipt journal. Test teardown asserts the fixture directory is removed. Socket creation and subprocess execution were prohibited in every case.
- [x] Preserved WI025 ZIP and historical pilot artifacts. No network, deployment, scheduler operation, real keys, provider, live data or Git writes.

## Reference documents

[Handoff](WI-20261212-ATS-030-handoff.md) · [Approved REQ](../user/REQ-20261212-ATS-006.md) · [Korean summary](../user/WI-20261212-ATS-030-summary.md). Injection per .claude/config/context-injection-rules.json for qa-integ, local integration review.

| Tier | Injected pointers |
|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md for governance, engineering and evidence |
| 1 | docs/policies/{security-policy,quality-gates}.md for custody and testing |
| 2 | docs/index.md, REQ-20261212-ATS-006, December 4 WI001 and December 12 WI001/011/012/014/016/020–027. [WI021](WI-20261212-ATS-021-evidence-pack.md) and [WI024](WI-20261212-ATS-024-evidence-pack.md) cover the dated PC adapter and negative cases. [WI025](WI-20261212-ATS-025-evidence-pack.md) and [WI026](WI-20261212-ATS-026-evidence-pack.md) own the original worker and erasure checks. scripts/deployment/backup supplies the protocols. scripts/validation/synthetic-full-restore, scripts/deployment/b2_nginx.py and src/main/resources/schema.sql are background pointers. |

## Evidence pointers

| Checkout file | SHA-256 |
|---|---|
| [b2_receipt.py](../../scripts/deployment/backup/b2_native/b2_receipt.py) | cb23c43e2381cc19c5f5e19617d72628787f55f43a75b9e7c0ffbe4db593ac59 |
| [test_b2_receipt.py](../../scripts/deployment/backup/b2_native/test_b2_receipt.py) | 5da94601d1a78c16c8cb92117a7b7512994163a7e49fd98612c6115e585a26b1 |

The starting files matched WI027, respectively a690ae8025d60bb370405b6801a460e13418977cdbf7cf622e8c8e2d4ed0ee41 and 466e05f6ec616df5a35747bc67c5e6f569193f746c77e5c4902d700a4519cd3d. [WI025 ZIP](../../build/WI-20261212-ATS-025/b2-daily.zip) remained 6aad3b67ddc18c174f1f90ef66b6bdb992c882d9ada24793a4726bd192c576af before and after review. WI031 owns the new combined candidate.

- b2_receipt.py lines 79–181 check the spent daily opportunity and ten assembled input files against the scheduler and live-service claims. They replay live.validate_inputs at the archived observation time, compare the prior state hash and expected snapshot inventory, and match the owner invocation, unit, machine, boot and source processes to the admission and service evidence. The first attachment has no predecessor. Subsequent records require the previous result and state digests. Failure requires an explicit HOLD, an empty scheduler lock directory, no result and stage-consistent evidence. A post-capture service change reports failure even if the online state says COMPLETE.
- Lines 182–235 enforce the observed, captured, verified, released and published clock order, exact attempt sets and stable probe. Lines 236–331 require one private state copy, one private seal and one PC artifact per consumed result. The new 32-byte state/b2-YYYY-MM-DD.seal is a domain-separated HMAC over the private state digest, exact signed packet digest and bound ledger evidence. The existing state/b2-YYYY-MM-DD.json remains the original state bytes or the empty object for an explicit failure. The PC receives the same minimal wire format. Publication rechecks the successful erasure witness, spool, key, current ledger and private evidence before the final clock check and no-replace public hard link.
- test_b2_receipt.py lines 25–121 isolate owner, Linux paths, service evidence, witness, spool and clock. The fixture uses the real dispatch_attached and attach_v2 file writers with synthetic service and proof inputs. A private instance of daily_windows.py uses the successor policy, dates and window in process. evaluate, verify_artifact and ReceiptJournal run against actual publisher bytes. The SQLite connection is closed by ExitStack. No polling task, network proxy, real systemd owner, provider or erasure authority is exercised here.

## Commands and tests

Run from the repository root, applying the test skill to the Python unittest framework used for deployment scripts.

~~~powershell
python -I -B -m unittest discover -s scripts/deployment/backup/b2_native -p test_b2_receipt.py -v
~~~

| Run | Result |
|---|---|
| [Initial regressions](../../build/WI-20261212-ATS-030/before.log) | 10 failures. A one-second in-window re-sign conflicted in the PC journal but passed server replay. Rehashed old private data, changed staged approval or paired service observations, unexpected attempts, a false initial predecessor, wrong lock or HOLD stage, pending private write and missing final witness check were also accepted. |
| [First correction](../../build/WI-20261212-ATS-030/after.log) and [expanded tests](../../build/WI-20261212-ATS-030/extended.log) | 23/23 and 12/12 passed, overlapping. |
| [Owner mismatch](../../build/WI-20261212-ATS-030/owner-before.log) and [recheck](../../build/WI-20261212-ATS-030/owner-after.log) | Rehashed owner and claim with a different invocation were accepted. Corrected and checked 3/3. |
| [Last-check drift](../../build/WI-20261212-ATS-030/last-check-before.log) and [correction](../../build/WI-20261212-ATS-030/last-check-after.log) | A scheduler result changed during the final witness callback was published. Revalidation blocked that case. The focused group had eight passes and one test fixture error. A Windows path substitute allowed only the current day's proof. [Fixture recheck](../../build/WI-20261212-ATS-030/fixture-recheck.log) passed 4/4 after including archived proof paths within the same temporary inputs root. |
| [Final](../../build/WI-20261212-ATS-030/final.log) | **36 passed, zero failed or skipped in 20.078 s**. SHA-256 ea770230a99ea55ce51e1eaca5efbc8fe013c3863ce38cb8ca9c27587b58a084. Counts exclude all earlier runs. |

The final suite includes seven dated journal slots, 14 plus seven distinct synthetic IDs, negative status after success, same-byte duplicates, a conflicting valid signature, missing or changed private evidence, interrupted links, lost acknowledgment, a racing destination, clock rollback, release strictly before 03:29 KST and publication through 03:30. A mocked lost acknowledgment verifies already-linked bytes without another write or capture.

## Risks and rollback

- Preserve the entire private state and inputs tree, ledger identities, key and dated spool together. The new seal shares the receipt key. It detects inconsistent copies under trusted custody. Compromise of the key and private records together is outside this guarantee. The separated files are individually durable and create-only. A crash between them requires offline reconciliation. Never clear a claim or recreate a missing seal from a historical result.
- Actual Linux custody, durability under power loss, concurrent privileged writers, native clock and time budget, independently delivered erasure witnesses, HTTPS access, PC enrollment and scheduling, alerts, capture and restore remain unverified here. A signed release still carries no restore verification. Withhold this candidate to withdraw the local change. Retain historical evidence without overwriting or migrating earlier receipts.
- WI030 feeds WI031 together with WI028 and WI029. Rebuild and cross-check the exact combined archive there.
