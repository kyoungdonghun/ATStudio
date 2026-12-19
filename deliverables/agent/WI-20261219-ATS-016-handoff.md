[WI HEADER]
WI ID: WI-20261219-ATS-016
REQ: REQ-20261219-ATS-007
Agent: re
Depends On: -
Blocks: -
[WI SUMMARY]
Why: WI015 observed a coordinated app restart upon DB crash. Verify real isolated app readiness afterward.
Scope (in/out): Local build/WI-20261219-ATS-016/full.py to run by MA only in an isolated scratch environment. Reuse vetted WI010 stage and WI011 fixture via supplied source. Two real systemd service units in /run, DB and app with Requires and After and JoinsNamespaceOf the DB, strict private networks, synthetic data only.
DoD: Actual Java and mysqld restart policy confirmed by fresh invocations and catalog, synthetic audio, media hash and DB census. Cleanup on failure.
Constraints/Forbidden: No actual remote execution by agent, production changes, user data, creds, external calls or daemon-reload. No new agents.
[ACCEPTANCE CRITERIA]
Functional: No production process targeting. Check lab cgroups by pidfd. Bounded runtime before 22 KST. No secrets in output.
Performance: Limit aggregate memory 1800M and CPU 130 percent. Under 400s.
Quality: local checks and source pins.
[INPUT POINTERS]
Tier 0: docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md
Tier 1: docs/policies/security-policy.md
Tier 2: docs/index.md, deliverables/user/REQ-20261219-ATS-007.md, deliverables/agent/WI-20261219-ATS-012-evidence-pack.md, build/WI-20261219-ATS-010/host.py, build/WI-20261219-ATS-011/dbapp.py, scripts/deployment/b2_recovery/rehearse.py
[OUTPUT CONTRACT]
Use create-wi-evidence-pack for deliverables/agent/WI-20261219-ATS-016-evidence-pack.md and deliverables/user/WI-20261219-ATS-016-summary.md.
[TRACEABILITY REQUIREMENTS]
Report local checks, limitations and host checks separately.
