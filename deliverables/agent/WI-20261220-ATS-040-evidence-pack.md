# WI-20261220-ATS-040 Evidence Pack

## Summary

2026-12-20 KST · qa-integ · local Windows · main 2076274 with uncommitted changes. Prepared read-only admission checks for the synthetic Linux rehearsal of ats-local-11c-20261220.

## Reference Documents

- [Handoff](WI-20261220-ATS-040-handoff.md) and [approved REQ](../user/REQ-20261220-ATS-013.md). WI-20261220-ATS-024 through 037 summaries and evidence are historical context, especially [WI 037](WI-20261220-ATS-037-evidence-pack.md).
- Tier 0 under docs/standards/ includes core-principles.md, development-standards.md, documentation-standards.md, glossary.md and frontend-standards.md.
- Tier 1 under docs/policies/ includes quality-gates.md, security-policy.md, access-control-policy.md and versioning-policy.md.
- Tier 2 pointers include docs/index.md, docs/templates/eval-report-template.md and .agents/skills/react-best-practices/AGENTS.md. Role mapping uses .claude/config/context-injection-rules.json.

## Changed Files

- scripts/sales_isolation/preflight.py checks file inventory, pinned release identity, local privileges, loopback, TCP tables, headroom and tools.
- scripts/sales_isolation/test_preflight.py covers synthetic inputs and rejection.
- scripts/sales_isolation/README.md specifies trusted input, private prefixes, native tests, stop conditions and shutdown.

## Commands and Tests

- `python -B scripts/sales_isolation/test_preflight.py -v` passed 6/6 covering capacity, drift, idle and occupied ports, tool signatures and unsupported platform.
- `python -I -B scripts/sales_isolation/preflight.py` on Windows gave expected HOLD and exit 1 for Linux and Python 3.10+.

## Risks / Rollback

No native Linux validation, real data, credential use, VPS access, installation, networking or backup changes. Available capacity and external isolation still require a target check. The proposed 2 GiB memory and 3 GiB temporary disk floors are assumptions. Hold on any failed check and discard the local candidate. Rebuild with reviewed pins after changes. No deployed state to revert.
