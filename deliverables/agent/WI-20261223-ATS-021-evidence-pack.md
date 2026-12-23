# Evidence Pack · WI-20261223-ATS-021

## Summary

QA integration prepared a bounded WI083 handler extension for December 23 KST and verified it locally on Windows.

## Scope / DoD Check

- [x] Add one selected date to the existing policy and a single authenticated receipt query on the existing status location.
- [x] Preserve the exact original handler, require pinned inputs, refuse replay and exercise rollback.
- [x] Check the PC adapter against the generated handler with a synthetic transport and keep field results separate.

## Reference Documents (Tier 0–2)

The [handoff](WI-20261223-ATS-021-handoff.md) supplied the following pointers under `.claude/config/context-injection-rules.json` for qa-integ, integration and deployment review, required tiers 0 and 1.

| Tier | Context | Use |
| --- | --- | --- |
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` | Scope, traceability and terminology |
| 1 | `docs/policies/{security-policy,quality-gates}.md`, `docs/architecture/system-design.md` | Redaction and verification boundaries |
| 2 | [Decision entry](../../docs/index.md#current-decision-entry), [REQ002](../user/REQ-20261223-ATS-002.md), [roadmap](../user/REQ-20261220-ATS-031.md), [prior checkpoint](../user/WI-20261220-ATS-121-summary.md) | Authorization, scope and exclusions |
| 2 | [WI016](WI-20261223-ATS-016-evidence-pack.md), [WI083](WI-20261213-ATS-083-evidence-pack.md), [deployment scripts](../../scripts/deployment/b2_evening_live/) | Previous state, exact route and protocol |

The MA narrowed execution to one KST slot and the existing nginx location, with no nginx or service changes. React references do not apply.

## Evidence Pointers

- [continue_route.py](../../scripts/deployment/b2_evening_live/continue_route.py#L30) renders from pinned bytes and checks the generated digest, historical names and date set. Only `GET status?receipt=2026-12-23` relative to the existing policy prefix selects the new receipt. No nonce is accepted on that query. Before 23:30 it returns 204 with no body. Later it calls the original receipt verifier for `2026-12-23.json`. The original late inspection cutoff remains January 12, 2027 inclusive.
- [Context and probes](../../scripts/deployment/b2_evening_live/continue_route.py#L56) compare the three nginx file hashes and the expected unit bytes, socket and service state. The operator reported a matching active site and core hashes, root-owned handler mode 0400, active socket and nginx using `/etc/atstudio/nginx/nginx.conf` at 16:50 KST. QA did not access the host. The existing [location](../../scripts/deployment/b2_evening_live/route.py#L106) has an IP allow rule and Unix proxy without a replacement URI.
- [Exchange and guards](../../scripts/deployment/b2_evening_live/continue_route.py#L90) use the existing operations lock, exclusive staging, exact pair, mode and time checks, Linux rename exchange and directory sync. The listener starts a handler per connection. The only persistent writes target the handler and its sibling exchange file.
- [Tests](../../scripts/deployment/b2_evening_live/test_continue_route.py) and [user summary](../user/WI-20261223-ATS-021-summary.md) complete the change set alongside this pack. Original route source files stay unchanged.

## Commands & Outputs

Local `git status -sb` and `git rev-parse HEAD` showed a dirty main at `7fec0b9010a6520ed86d68837b3e370bb53c867a`. `Get-FileHash` and the renderer gave these SHA-256 identities.

| Input or output | SHA-256 |
| --- | --- |
| route.py | `2e67eced2450d31ab0c78069765e8fcf7bc149a487b852e78483e7feac54f660` |
| Original route_handler.py | `9a7cd5049b7978dd0748a4fa207fcd7a58effe9146f170a50aeb7ddc1e99e488` |
| Active site | `4ed39c4c3f3892a144a7a9b009edf4d2d1a87c31d4156242c3d8440e7d512c61` |
| continue_route.py | `bc097fcf7eab4750917552e2e6b384a1a8773e682a12e5e57a56541376ff20d7` |
| Generated handler | `e3785802e880beb5c4ba42391ad701653228679b9b76a1204ecefee71e5a77e5` |

## Tests

From the repository root, `python -I -S -B scripts/deployment/b2_evening_live/test_continue_route.py -v` passed 10 initial cases and all 13 after adding PC integration, clock and exchange checks. The [PC test](../../scripts/deployment/b2_evening_live/test_continue_route.py#L78) exercised the WI020 Channel with mocked HTTPS, passed its generated request target and authorization into the rendered handler and verified the returned synthetic receipt. Other cases covered 204 framing, wrong methods, auth, altered queries, missing receipts, MAC tampering, ticket time boundaries, excluded dates, drift, replay and recovery after a failed probe. No test failed. A PowerShell search initially passed a wildcard path literally to ripgrep and was corrected with a glob filter.

## Risks / Rollback

The QA run did not use real credentials, SSH, nginx, Linux filesystem operations, task registration, provider calls or production data. Signing and low-level exchange were simulated. In a separately authorized operator session, verify both script hashes and use a private root-owned 0700 staging directory containing `route.py` and `continue_route.py`. Run `python3 -I -S -B /absolute/private/continue_route.py check`. Only `original` admits `apply`. Verify `extended` using `check` and require WI020 readiness through real nginx. No ticket is sent in these route checks.

Before 22:51 on December 23 only, while no ticket, receipt or day directory exists, `rollback` exchanges the exact extended and original files back. The staged candidate remains in `route_handler.py.wi021-exchange` and blocks reuse. If status is ambiguous, run only `check` and reconcile both bytes and the other WIs. Hold after any drift or when the window opens. Preserve claims, evidence and prior data. A successful route probe alone cannot establish scheduling, storage or recovery.
