# Evidence Pack · WI-20261213-ATS-081

On 2026-12-13 the Windows worker completed a synthetic seven-day issue and monitoring run under a disposable DPAPI identity directory. The MA owns all actual enrollment and installation actions.

## Scope and references

- [Handoff](WI-20261213-ATS-081-handoff.md), [approval](../user/REQ-20261213-ATS-007.md) and [starting point](WI-20261213-ATS-078-field-addendum.md).
- Injected per the handoff and context-injection-rules.json. Tier 0 core principles, development, documentation and glossary. Tier 1 security policy and approval boundaries. Tier 2 WI005 PC adapter, WI062 custody, WI078 transition evidence, daily_windows.py and the existing operator alert sender.

## Evidence and tests

- scripts/deployment/b2_evening_live/pc_monitor.py handles DPAPI, signed tickets, authenticated reads, immutable claims, alerts and late observations. pcSigner.java signs only via private pipes. The daily key is independent of the WI062 recovery key. The protocol uses application signatures and HMAC over the existing HTTPS origin and the WI083 restricted route. No SSH key is saved.
- python -I -S -B scripts/deployment/b2_evening_live/pc_test.py -v passed 13/13, including seven dates, rollback, altered and late receipts, lost acknowledgements, old nonce, delayed verification, failure, claims, GET parser and Java to OpenSSL signature interoperability.
- scripts/deployment/b2_evening_live/pc_install.ps1 -Action Preview built a disabled interactive limited task with 16 triggers. A hidden pythonw dry fixture returned 0. A mismatched digest returned 76. See build/WI-20261213-ATS-081/{tests.log,pins.txt,preview.log,launcher.log}.

## Risks and rollback

Seven dates run December 13 through 19 KST. Logon or 22:53 and 22:58 triggers may issue once per day during the signing window. The PC must be awake and signed in. Polls begin at 23:35 and retry unresolved observations hourly up to eight checks. Only actual faults may claim one operator alert per date in December. Local tests did not contact the provider, register a task, or inspect production material. A completely rolled-back PC or unseen ledger changes cannot be detected solely from dated digests. This key never approves recovery.

Use the matching installer Disable mode to stop future invocations, preserve journals and reconcile any possible submission before a change. Do not reset claims or repeat provisioning.
