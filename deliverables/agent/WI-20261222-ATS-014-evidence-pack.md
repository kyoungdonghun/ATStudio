# Evidence Pack · WI-20261222-ATS-014

## Summary

On 2026-12-22 KST, se completed the Windows offline PC sale with the reviewed NHN worker, isolated MySQL, Java application and Chrome. Main 207627434fa350a8908f9d4eb02d1115a9ce9496 plus working changes. [Summary](../user/WI-20261222-ATS-014-summary.md).

## Scope / DoD

- [x] Kept the prior operator, SENS files, reviewed hashes and frontend artifacts intact. The new entry accepts no arguments or operator credentials. Synthetic trial approval reserves two local units for the current KST day.
- [x] Checked relay acceptance and the verified designated account before each of prepare, consent and confirmation. A failed or interrupted step blocks subsequent dispatch.
- [x] Exercised signup, actual token consumption, login, checkout, one simulated issue and charge, one matching receipt and callback replay with no second confirmation. No original download or refund.
- [x] Verified negative cases including insufficient reservation, ambiguous account, out-of-order and concurrent requests, missing acceptance and interrupted responses.

## Reference documents

[Handoff](WI-20261222-ATS-014-handoff.md) under [REQ](../user/REQ-20261222-ATS-006.md), MA scope injection for se under .claude/config/context-injection-rules.json, Tier 0 required. Handoff references by tier follow.

| Tier | Documents | Purpose |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope and engineering standards |
| 1 | docs/policies/{security-policy,quality-gates}.md | Isolation and test boundaries |
| 2 | docs/index.md, REQ above, deliverables/user/WI-20261222-ATS-003-summary.md, scripts/nhn_mail/{README,PC,VPS}.md | Local candidate and integration boundaries |

[WI141](WI-20261220-ATS-141-evidence-pack.md) supplies the fixture. [WI139](WI-20261220-ATS-139-evidence-pack.md) supplies the later PC archive identity.

## Evidence pointers

- [trial.py](../../scripts/nhn_mail/trial.py#L32) lines 32–59 serialize billing edge requests and bind the used verification token to the active individual, fixed recipient, database instance and release. Lines 61–70 capture only accepted synthetic mail. Lines 80 onward start the disposable fixture and authenticated SMTP listener, invoke PcMail.trial via offline_bridge, validate the ledger, protected attempt results, Java counters and listener cleanup.
- [trial_test.py](../../scripts/nhn_mail/trial_test.py) adds six tests. Existing test_pc_candidate adds protocol, journal, worker and delivery hold coverage.
- PC archive SHA-256 b35f382bb6c80d701e4d940a58000717f529a48ce1a533fae5f401437ddcbdaa before and after. [nhn_bridge.py](../../scripts/nhn_mail/nhn_bridge.py#L21) pins the WI010 worker and three Jackson libraries. OfflineBridge substitutes the Java HTTP exchange.

## Commands and results

From the repository root with the reviewed local distributions, MySQL 8, Java 17, Chrome, Node and Playwright already present.

    $env:PLAYWRIGHT_MODULE=Join-Path $env:LOCALAPPDATA 'npm-cache/_npx/e41f203b7505f1fb/node_modules/playwright-core'
    python -I -B scripts/nhn_mail/trial.py
    Push-Location scripts/nhn_mail
    python -B -m unittest -q trial_test test_pc_candidate
    Pop-Location

Integration exited 0 on the first run. One verified account, three guarded checkout steps, one synthetic STANDARD monthly KRW 9,900 payment, two offline acceptances. Ports 19125, 19412 and 19413 closed. Removed one unused hashlib import afterward. Unit suite ran 30 tests in 18.898s, all passed. The 2027-01-01 fixture accepted two reserved units without the prior December restriction. It refused one unit, unreconciled usage, wrong date and state reuse.

## Risks / rollback

The check applies to this loopback edge. It does not mediate separate direct backend clients. The local reservation models approved capacity without reading an operator budget or authorizing expenditure. The synthetic browser consumes an email link. The worker simulates provider acceptance only. No external TEST, LIVE, sender enrollment, real recipient, inbox delivery, payment, scheduled job or deployment was attempted. The temporary fixture is discarded on exit. Stop using this separate entry to roll back. Leave all prior journals and reviewed artifacts untouched. No downstream WI is blocked by WI014.
