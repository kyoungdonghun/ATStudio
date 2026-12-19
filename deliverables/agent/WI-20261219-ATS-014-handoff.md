[WI HEADER]
WI ID: WI-20261219-ATS-014
REQ: REQ-20261219-ATS-007
Agent: se
Depends On: -
Blocks: -
[WI SUMMARY]
Why: B2 operational recovery following WI012.
Scope (in/out): Implement local scripts/deployment/b2_recovery/fallback.py self-contained stdin sudo python3 -I -S -B - via MODE=CHECK/APPLY/STATUS/UNDO. Safely update ONLY inactive stale active-site.conf.wi130-held from pinned current site replacing ONLY root wi130-ui with wi112-ui, check dead old mismatches exactly 18 allow lines, backup protected private old copy for undo (not nginx include) or secure reversible exchange, nginx -t main and nginx.conf.wi130-held-test actual files, no live config change or reload. Provide reusable safe rollback path/tool for future UI restore from active config only preserving deny and ACL and detecting drift, not activated. Read build/WI-20261213-ATS-130/actions.py & rollback.py (no payload printed). Tests.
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
Use create-wi-evidence-pack for deliverables/agent/WI-20261219-ATS-014-evidence-pack.md and deliverables/user/WI-20261219-ATS-014-summary.md.
[TRACEABILITY REQUIREMENTS]
State evidence owner, local and host results separately and rollback steps.
