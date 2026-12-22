---
version: 1.0
last_updated: 2026-12-22
project: ATS
owner: se
category: evidence-pack
status: complete
---

# Evidence Pack: WI-20261222-ATS-007

## Summary

One-shot Python launcher and isolated Java exchange for four local candidates under [REQ](../user/REQ-20261222-ATS-003.md).

## Scope / DoD Check

- [x] Exact four stage B JARs copied from verified bytes into private temporary classpaths. Explicit absolute JDK path and independent route binding for real entry point.
- [x] Allowlisted environment, 65,536-byte input, 2,048-byte output, 20-second worker budget and no automatic replay.
- [x] Offline integration and negative cases. No installed or historical files changed.

## Reference Documents (Tier 0-2)

[Handoff and context pointers](WI-20261222-ATS-007-handoff.md), se, local integration per .claude/config/context-injection-rules.json. Tier 0 core principles, documentation standards, development standards and glossary. Tier 1 security policy. Tier 2 docs/index.md and eval report template. [Design](../user/WI-20261222-ATS-003-summary.md) and [worker contract](../../scripts/nhn_mail/README.md).

## Evidence Pointers

- scripts/nhn_mail/nhn_bridge.py — Bridge(dist=..., java=..., route=..., binding=..., app_key=..., secret_key=..., admin_pin=..., trial_pin=...). Protected provisioning must supply independent hashes per worker README. The caller verifies sender, event, route, recipient, content and limits and commits attempt and grouping before submit(kind, recipient, title, body, attempt, grouping). Use lookup(kind, recipient, attempt, grouping, start, end, request_id=None, mail_seq=None) for KST reconciliation. UNKNOWN always holds. Never auto-replay any status.
- scripts/nhn_mail/offline_bridge.py and test/OfflineBridge.java — synthetic fixture only. All calls inject fake Exchange. Reserved .invalid addresses use test Policy. Other synthetic addresses exercise Policy.fromLauncher.
- scripts/nhn_mail/test_nhn_bridge.py — four routes, lookup, real launcher pins, environment, input/output bounds, identity and response validation, corruption and timeout.

## Commands & Outputs

Windows, 2026-12-22 KST, se. Java 17.0.12 and Python 3.14. Used stage B build/WI-20261222-ATS-005/dist. From clean source first provide local Jackson cache per README and JDK 17 on PATH. Run from repository root with a new or empty output directory only.

```powershell
& ./scripts/nhn_mail/build.ps1 -OutDir ./build/WI-20261222-ATS-005/dist
Set-Location scripts/nhn_mail
python -B -m unittest -v test_nhn_bridge
```

## Tests

First run 4/5 passed. Private pipe helper raised TimeoutExpired, already caught by the public bridge. Normalized helper to empty response and reran test_pipe_limits alone successfully. Added launcher pin coverage. Final 6/6 passed in 21.690 s.

## Risks / Rollback

No service activation, provider, receipt, credential store, billing or installed JDK verification. Provisioning must secure local JDK, temporary directory, clock, approval pins and caller. The timeout bounds pipe and process waits, assumes responsive local filesystem and OS process creation. Synthetic lookup returns a constructed record. Exclude fixture and tests from deployment. To roll back omit the candidate and its consumers, retain claims and reconcile before any future activation.
