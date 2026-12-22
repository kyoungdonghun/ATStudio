[WI HEADER]
WI ID: WI-20261222-ATS-007
REQ: REQ-20261222-ATS-003
Agent: se
Depends On: Stage B
Blocks: none
[WI SUMMARY]
Why: Stage C local integration
Scope (in/out): Under scripts/nhn_mail/ only. nhn_bridge.py, offline_bridge.py, tests and Java test fixture only for shared subprocess launch. Verify exact four JAR hashes, route identity, bounded result, timeouts, sanitized env, refusal, no retries. Provide safe isolated synthetic Java fake using actual Main.run and fake Exchange for all routes, never use real network. Document interface.
DoD: Local tests of new paths and prior controls.
Constraints/Forbidden: No network, real secrets, users, billing, deployments, schedule access, Git writes or nested delegation.
[ACCEPTANCE CRITERIA]
Functional: scripts/nhn_mail/ Python 3 stdlib import nhn_bridge. bridge instance pinned per route: bridge.route ('B2','OPERATOR','PC','TRIAL'), bridge.binding (opaque 64 lower hex route pin), bridge.submit(kind, recipient, title, body, attempt, grouping) -> dict {status: ACCEPTED/UNKNOWN/REJECTED/REFUSED, requestId?, resultCode?, mailSeq?}, bridge.lookup(kind, recipient, attempt, grouping, start, end, request_id=None, mail_seq=None) -> dict {status:MATCHED/UNKNOWN, ...}. start/end KST yyyy-MM-dd HH:mm:ss. Attempt and grouping generated independently by caller secrets.token_hex(16) each, persist BEFORE call along with binding, kind, time, recipient hash only. Missing/malformed/lost responses held, never replay. Tests fake bridge per agent plus 007 provides real subprocess synthetic bridge via from offline_bridge import offline_bridge; offline_bridge(dist, route, admin=None, trial=None) where dist is Path of four JARs, admin and trial synthetic recipient strings, returns bridge with real Java Main.run + synthetic Exchange; default responds ACCEPTED. Test addresses e.g. ops@example.invalid. All tests from scripts/nhn_mail using python -B -m unittest. Keep all other code, historical pins, installed artifacts unchanged. No changing old tracked files. No real provider or localhost service. Use separate successor modules.
Performance: bounded dispatch
Quality: tests with synthetic state in an isolated workspace
[INPUT POINTERS]
Tier 0: docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md
Tier 1: docs/policies/security-policy.md
Tier 2: docs/index.md, docs/templates/eval-report-template.md
REQ/Context Docs: deliverables/user/REQ-20261222-ATS-003.md, deliverables/user/WI-20261222-ATS-003-summary.md, deliverables/agent/WI-20261222-ATS-002-evidence-pack.md, scripts/nhn_mail/README.md
Files: deploy/single-vps/restricted-mail/relay.py, scripts/validation/sales_pc/pc_mail.py, scripts/deployment/b2_evening_live/pc_monitor.py
Repro/Logs: offline only
[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261222-ATS-007-summary.md
Agent-facing -> deliverables/agent/WI-20261222-ATS-007-evidence-pack.md
Handoff Packet -> deliverables/agent/WI-20261222-ATS-007-handoff.md
[TRACEABILITY REQUIREMENTS]
Evidence pointers, tests, limitations and rollback. Use create-wi-evidence-pack.
