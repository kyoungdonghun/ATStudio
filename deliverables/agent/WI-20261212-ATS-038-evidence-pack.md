# WI-20261212-ATS-038 · B2 Windows observation adapter

2026-12-12 KST · pg · local Windows Python 3.14.3 · main `0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81` with existing shared changes.
[Approved REQ008](../user/REQ-20261212-ATS-008.md) · [Handoff](WI-20261212-ATS-038-handoff.md) · [Korean summary](../user/WI-20261212-ATS-038-summary.md)

## Summary and scope

The reusable PC adapter accepted seven exact synthetic WI031 receipts, stopped after the seventh date and preserved the separate pilot implementation.

- [x] Require an independent date, B2 enrollment input, isolated journal and explicit read callback. Reject the previous probe, stale policy, wrong day and inconsistent storage.
- [x] Reuse the original poll loop. Distinguish power gaps, late receipt, signed failure, unresolved transport, retries, terminality and alert uncertainty. Compare independent bytes without writing.
- [x] Preserve the pilot, historical artifacts and unrelated work. No network, registration, installation, credentials, real messaging, spending, backup operation, production data or Git writes.

## Reference documents

Injection under `.claude/config/context-injection-rules.json` for pg, local security and reliability work.

| Tier | Handoff references and purpose |
| --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md for scope, Python, evidence and terms |
| 1 | docs/policies/{security-policy,quality-gates}.md for private material and tests |
| 2 | docs/index.md, REQ-20261212-ATS-008 and WI-20261212-ATS-001/020/021/024/028/029/030/031/032/033/034/035 evidence for the finite pilot, B2 candidate and boundaries |
| 2 | scripts/deployment/backup/{b2_native,b2_rehearsal,successor,daily_native} and build/WI-20261212-ATS-031/b2-daily.zip for the packet, calendar and local test contract |

## Evidence pointers

| Source or retained output | SHA-256 |
| --- | --- |
| [Adapter](../../scripts/deployment/backup/b2_pc/adapter.py) | `211dbea2b37f4adce3c8eebc0e6594e9f43f7f21a65a4aaa2851f1ad0bfa8804` |
| [Tests](../../scripts/deployment/backup/b2_pc/test_adapter.py) | `d5262bd753900497f59ba019e5d11d2f6c7e52b363b5319d6671ab1d7ebeb357` |
| [Integration contract](../../scripts/deployment/backup/b2_pc/README.md) | `3afa4a6ebe9ca47520de118dac101e7321de22aa842dff6632e564a4ef0ac3ab` |
| [WI031 worker](../../build/WI-20261212-ATS-031/b2-daily.zip) | `4e85baae1a2bb4514bae14b449ce04f913b3986e8440e51611f5469004be472b` |
| [Unchanged poller](../../scripts/deployment/backup/daily_windows.py) | `8aa6ac67cc03b1cb2912fc15c602b8ef99e944fc2dac1879c8667d9878784181` |
| [Synthetic result](../../build/WI-20261212-ATS-038/synthetic.json) | `7b9715a1b2d1faf88c14322ac49b66b995f84f21542dc328cb3f8661a64a33a4` |
| [Inputs and logs](../../build/WI-20261212-ATS-038/SHA256SUMS) | `4155d41704a469ec6051a15bde2e1da9596831fce5a6c3c797291da41d5e0ac3` |

[Monitor](../../scripts/deployment/backup/b2_pc/adapter.py#L32) loads a private instance of daily_windows for each policy. It keeps poll and finished intact. [Storage binding](../../scripts/deployment/backup/b2_pc/adapter.py#L91) checks the date-specific store and a domain-separated HMAC commitment. A foreign schema or key is refused. [Probe and packet](../../scripts/deployment/backup/b2_pc/adapter.py#L112) checks precede acceptance into the original ReceiptJournal. Only the exact policy plus LF maps to the internal marker. Signed packets require the expected sequence, target, source, publication window, capture before 03:29 and a distinct snapshot.

[Alert claims](../../scripts/deployment/backup/b2_pc/adapter.py#L151) default to LOCAL_ONLY. When a new callback is supplied, an uncertain claim is committed before attempting it. Only literal True records acceptance. [Review](../../scripts/deployment/backup/b2_pc/adapter.py#L167) checks signed rows, status, alert and retry consistency before and after polling. [Independent comparison](../../scripts/deployment/backup/b2_pc/adapter.py#L203) checks the exact accepted bytes read-only.

## Commands and tests

From the repository root with a dedicated process. Retained outputs used the fresh build/WI-20261212-ATS-038 directory. Existing outputs must be preserved.

```powershell
python -I -B -m unittest discover -s scripts/deployment/backup/b2_pc -p test_adapter.py -v
$out = 'build/WI-20261212-ATS-038'
Get-FileHash "$out/SHA256SUMS"
Get-Content "$out/SHA256SUMS" | ForEach-Object {
    $hash, $file = $_ -split '  ', 2
    if ((Get-FileHash -LiteralPath $file).Hash -ne $hash) { throw 'WI038_DRIFT' }
}
```

- [First](../../build/WI-20261212-ATS-038/first.log) passed 11/11 in 0.164 s. A subsequent separate in-memory probe with `sqlite3.connect(":memory:", autocommit=True)` reproduced an active transaction after initialization followed by OperationalError on poll. The adapter now rejects this mode before DDL. The new regression asserts the schema stays empty.
- [Review](../../build/WI-20261212-ATS-038/review.log) passed **15/15** in 0.214 s with no failures or skips. Counts overlap. Python unittest followed the project test reporting convention. The scope excluded Java and browser suites.
- The test fixture checks the WI031 ZIP and custody through WI033, calls its packaged b2_receipt._payload and signs only synthetic bytes in memory. The local poll method has the original code object contents. December 29, 2026 through January 4, 2027 KST remained quiet at 03:34:59 and accepted each day at 03:35. A separate Python -I -S -B check repeated the loop twice with a socket and subprocess audit hook. Both summaries matched, with 14 in-memory requests, 7 exact comparisons, no alerts and terminality only on day 7.
- Other cases cover concurrent leap-year calendars, wrong probe or response type, stale policy and day, malformed and oversized packets, wrong MAC, publication and release cutoffs, repeated snapshots, changed signed bytes, pilot store refusal, attached database, clock rollback and orphan records. SQLite backup into another memory connection simulates restart. A late older day preserved the newer accepted slot. Seven missing dates each exhausted eight hourly attempts with seven local alerts and an overall hold. Synthetic acceptance and uncertain callback exceptions each produced one attempt.

## Risks, rollback and follow-up

The host owns private ACL checks, fresh key provenance, deferring actual enrollment, authenticated TLS transport, exclusive polling and any separately approved delivery. Native disk durability, scheduler behavior, proxy, mail, costs and real seven-day receipt or restore evidence remain unverified. The PC payload does not prove the repository or current erasure ledger. A terminal report can still be on hold.

Withhold these new local files on drift and preserve every prior receipt, claim, log and artifact. No service rollback is required. WI039 owns independent integration with WI036 and WI037.
