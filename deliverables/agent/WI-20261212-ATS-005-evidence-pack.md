# Evidence Pack — WI-20261212-ATS-005

## Summary

On 2026-12-12 KST, SE prepared a pure in-memory B2 Nginx site renderer on main at 0d2299e plus the local WI003 and WI005 changes. It does not connect, write, reload, or install. The MA supplied pinned configuration hashes and aggregate facts from its separate read-only preflight. This WI used synthetic fixtures and public templates only.

## Reference documents and scope

| Tier | Handoff input | Application |
| --- | --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope, traceability and review |
| 1 | docs/policies/{security-policy,quality-gates}.md | Credential and verification boundaries |
| 2 | docs/index.md, deliverables/user/REQ-20261212-ATS-001.md, [WI005 handoff](WI-20261212-ATS-005-handoff.md), deploy/single-vps/nginx, scripts/deployment/backup/daily_native/install.py, frontend/src, .agents/skills/react-best-practices/AGENTS.md | ACME, aliases, limits, monitor fragment, route inventory |

Injection role SE per .claude/config/context-injection-rules.json. [WI003](WI-20261212-ATS-003-evidence-pack.md) supplies the B2 frontend inventory.

## Evidence pointers

- scripts/deployment/b2_nginx.py — render_candidate(active_site, http_config, proxy_config) takes bytes. All three SHA256 pins must match the December 12 baseline. HTTP and upstream template renders independently match those pins using the known host, www-data and loopback port 18081. The generated site references the unchanged proxy include. New web root is /opt/atstudio/releases/20261212-b2-test/frontend.
- _monitor_fragment checks the exact eight locations from scripts/deployment/backup/daily_native/install.py configure_https. Only one global IPv4 source, GET restriction, satisfy all, Basic authentication, private no-store and the exact file aliases for the probe and December 5–11 can pass. The outer pin binds the specific approved configuration. New monitor dates or any reconfiguration require review. No receipt contents or private source addresses are committed.
- _candidate uses the authenticated listening template's pre-route header and the TLS paths in deploy/single-vps/runbooks/www-alias.md. It appends the existing www template and retains the original certificate lineage and HTTP-01 webroot. scripts/deployment/frontend_cache.py supplies the HTML and hashed asset cache maps. The new release requires a complete isolated frontend generation.
- _locations uses the UI list and explicit controller methods. Only canonical stream and download addresses reach the media proxy with all eight connection zones from https.conf.template. HEAD requests for email verification or downloads cannot consume a token or entitlement. The three thumbnail directories route through Spring. Playlist create/update use the normal sales multipart limits to support image upload. Listening-only catalog, internal diagnostics, arbitrary storage paths and trial auth pages are absent.
- scripts/deployment/test_b2_nginx.py — offline fixture only. This suite patches the site digest only for its synthetic buffer and separately checks rejection by the real pins. Its monitor source is synthetic and cannot be deployed. No credential files are needed.

## Reproduction and results

Run from the repository root with the existing Python 3 installation.

| Command | Result |
| --- | --- |
| python -I -B -m unittest discover -s scripts/deployment -p test_b2_nginx.py | 8 passed |
| python -I -B -m unittest discover -s scripts/deployment -p "test_frontend_cache*.py" | 21 passed |
| python -I -B -m unittest discover -s deploy/single-vps/nginx -p test_pilot_locations.py | 2 passed |

The first run stopped in fixture setup because a comment containing limit_conn was counted as a directive. Count only indented directives. The corrected suite passed. Router inspection covers 58 explicit paths out of 59 path entries, excluding the catch-all. Static text extraction from selling controllers found 131 concrete path samples and 167 method/path pairs. It excludes the two internal diagnostics, SPA forwarder and two listening-only controllers. This checks route patterns, not authorization outcomes. All 149 paths under build/WI-20261212-ATS-003/b2-final/assets matched one versioned asset rule via B2Contract.matches using a leading slash and a POSIX path relative to b2-final.

## Risks, rollback and handoff

Local nginx and an installed WSL distribution were unavailable. No native syntax check, operational source rendering, daemon start, TLS request, browser session or load test was performed here. The MA must verify the private pinned bytes at source, keep generated content private, run nginx -t on a separate complete candidate configuration, and check the paired B2 app, route behavior, range handling and receipt access before switching. Never override drift checks or print the rendered site. If a check fails before activation, retain the existing site. A later authorized switch needs a verified copy of the original site, frontend and matching app. Restore those together and recheck syntax, service health, evidence links and backup monitoring if rollback is needed.
