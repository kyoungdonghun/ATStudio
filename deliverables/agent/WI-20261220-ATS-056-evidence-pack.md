# Evidence Pack: WI-20261220-ATS-056

## Summary

Reviewed local proxy and package compatibility for the integrated sales TEST release. See [handoff](WI-20261220-ATS-056-handoff.md), [scope](../user/REQ-20261220-ATS-018.md) and [summary](../user/WI-20261220-ATS-056-summary.md).

## Scope / DoD Check

- [x] Check real screen and controller method coverage, including role entry points.
- [x] Align proxy body limits with supported form inputs and review request and response version handling.
- [x] Retest previous release behavior and record native verification limits.

## Reference Documents (Tier 0-2)

Context from the handoff under `.claude/config/context-injection-rules.json`, qa-integ, local configuration and assembly review.

| Tier | Reference | Use |
| --- | --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md | Scope, naming and records |
| 1 | docs/policies/{security-policy,quality-gates,access-control-policy,versioning-policy}.md | Trust boundaries and release consistency |
| 2 | docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md | Decision checkpoints and UI context |
| 2 | WI-20261220-ATS-050 through 053 | Earlier component and browser results |

## Evidence Pointers

- [Template](../../scripts/deployment/sales_integrated.conf.in) rejects stale or missing integrated write versions, retains the matching local origin requirement, hides both upstream identity headers and exposes the exact matching upstream identity on API and artwork responses. The template previously labeled every response with the proxy version. Static success has its own label. A version label does not grant a role or authenticate a caller.
- [Builder](../../scripts/deployment/sales_integrated.py) pins ats-local-13r-20261220 and the updated template, requires the app attachment policy, a client mode marker and an empty runtime directory. It preserves the existing 125 allowed and 46 held API entries plus five separate maintenance and pilot exclusions. The Java and SPA layers retain their independent checks.
- [Attachment limits](../../frontend/src/utils/validation.ts#L37) permit five 20 MiB parts. The previous 12 MiB request cap would reject even one 13 MiB file before the application could process it. Three attachment locations use the [Spring request ceiling](../../src/main/resources/application.yml#L44) of 120 MiB. The covered writes are POST questions, POST notices and PUT notices by ID. Reads and DELETE with declared bodies are rejected. Other locations keep the original 12 MiB ceiling. Request buffering stays enabled with a private disposable runtime as the expected prefix.
- [Tests](../../scripts/deployment/test_sales_integrated.py) check all 58 explicit SPA routes, 16 menu entries, methods and holds, attachment scope, header maps, stale clients and used runtime directories.

## Commands & Outputs

2026-12-20 KST, Windows, main 2076274 plus working files. Local test owner qa-integ.

- Before the template and builder changes the expanded suite had four failed checks out of nine. The old configuration failed the new write and response version, attachment headroom, header and clean runtime expectations.
- `python -B scripts/deployment/test_sales_integrated.py` passed 10 cases after adding map branch checks.
- `python -B -m unittest discover -s scripts/deployment -p "test_sales_release*.py"` passed 15 cases.
- A loopback HTTP server on an ephemeral port and headless Chrome observed the matching origin for same-origin POST fetch, XHR and the no-referrer laboratory fetch. No account data, external request or provider key was used.
- Against the previous 28b5fd08 package, both `read_web` and `base.verify_jar` with the new release ID rejected the previous identity with MIXED_RELEASE. The rebuilt app passed release and four schema checks. WI-057 records the final combined package.
- `python -B scripts/deployment/sales_integrated.py verify bcbf74d7916be7da13dc07d25c65efaa7461b2948f05fdb6f6a496a155a1e26c` accepted the 13r package with 158 web files.

## Risks / Rollback

The tests check generated routing, map branches and assembly offline. Native nginx parsing, header behavior, request buffering and large multipart transfers through nginx require a Linux rehearsal. A stale server can only be detected from its response after a request, so keep process ownership and startup identity checks. Use an isolated copy of the verified bundle for runtime logs. Stop the isolated release to roll back and keep previous evidence. No operational or backup changes.
