[WI HEADER]
WI ID: WI-20261219-ATS-013
REQ: REQ-20261219-ATS-007
Agent: se
Depends On: -
Blocks: -
[WI SUMMARY]
Why: B2 operational recovery following WI012.
Scope (in/out): Implement local scripts/deployment/b2_recovery/restart.py self-contained stdin sudo python3 -I -S -B - for CHECK/APPLY/STATUS/UNDO via variable MODE (MA supplies). Guarded atomic root-only dropins for atstudio, atstudio-b2-db and nginx. 3 unit drop-in content literal [Unit]\nStartLimitIntervalSec=180s\nStartLimitBurst=4\n[Service]\nRestart=on-failure\nRestartSec=5s\nRestartMode=direct\n and append RestartPreventExitStatus=78\n for app ONLY. systemd 255. Drop-in filename 95-atstudio-recovery.conf. Require pins communicated below, only daemon-reload never restart. Guard healthy services, time KST before 22, no conflicting pending configs; guard backup timer active enabled next unchanged and processes invocation, no scheduled jobs changed. Fail safe restore own changes and daemon reload. Local tests.
DoD: tested scripts with hashes ready for MA, evidence on local tests and MA field results.
Constraints/Forbidden: Local preparation only. No remote access, Git changes outside assigned files, live operations, secrets, new agents or external effects.
[ACCEPTANCE CRITERIA]
Functional: Preserve active process identities, download hold, current ACL and backup timer. Reject drift.
Performance: Bounded before backup window.
Quality: local negative tests, sanitized diagnostics, explain limitations.
[INPUT POINTERS]
Tier 0: docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md
Tier 1: docs/policies/security-policy.md
Tier 2: docs/index.md, deliverables/user/REQ-20261219-ATS-007.md, deliverables/agent/WI-20261219-ATS-012-evidence-pack.md, scripts/deployment/b2_evening_live/server_worker.py, build/WI-20261213-ATS-130/actions.py
[OUTPUT CONTRACT]
Use create-wi-evidence-pack for deliverables/agent/WI-20261219-ATS-013-evidence-pack.md and deliverables/user/WI-20261219-ATS-013-summary.md.
[TRACEABILITY REQUIREMENTS]
State evidence owner, local and host results separately and rollback steps.
