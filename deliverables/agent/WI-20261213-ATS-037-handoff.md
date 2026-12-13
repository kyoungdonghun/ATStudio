[WI HEADER]
WI ID: WI-20261213-ATS-037
Session: none
REQ: REQ-20261213-ATS-005
Agent: re
Depends On: WI-20261213-ATS-034
Blocks: WI038 final review

[WI SUMMARY]
B1 pre-backup input builder and verification for WI045 final_job. Reuse existing daily backup storage and bounded logic, expense and verification. Read build/WI-20261212-ATS-001/audit_completed.py, WI045, b1_transition and prior deployment code. Implement and test local-only script(s) to run on host later via MA for no-secret read-only precheck, assembling constrained final inputs from host data (no real permission minting, MA must confirm witness and user request), final result incl 14+1 IDs, full release. Keep scoped in scripts/deployment/backup/b1_field_inputs/ or scratch. Coordinate with WI036 agent b1service on interface now. Report early constraints, especially any native grant issue, aim 7–10 min.
Constraints: Local implementation, isolated synthetic tests and evidence only. MA alone uses authorized stock pinned operator for ALL remote connections/transfer/actions after validation. No external actions, no special privilege, no live data or credentials, no remote or Git writes for delegate. Do not change historical artifacts, pins or other agents' files. No package installation or consumption of a real claim. Never weaken gates. No further delegation.

[ACCEPTANCE CRITERIA]
- [ ] Positive and fail-closed tests for each transition with safe interruption and bounded timers. No blind retries, cross-tenant access, unpinned execution or uncontrolled cleanup. Report dependency/contract details and remaining holds immediately.
- [ ] Preserve identity, no exposure of private contents. Separate local proof from actual usage. Keep implementation minimal. Provide test command and operator invocation to MA for review before any actual use.

[INPUT POINTERS]
Tier 0 docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md
Tier 1 docs/policies/security-policy.md, docs/policies/access-control-policy.md, docs/policies/quality-gates.md
Tier 2 AGENTS.md, docs/index.md, .claude/config/context-injection-rules.json, docs/standards/evidence-pack-standard.md, docs/templates/eval-report-template.md, deliverables/user/REQ-20261213-ATS-{002,003,004,005}.md, deliverables/user/REQ-20261212-ATS-008.md, deliverables/agent/WI-20261212-ATS-{001,045,047}-evidence-pack.md, deliverables/agent/WI-20261213-ATS-{006,009,010,011,016,017,019,020,029,031,033,034}-evidence-pack.md, scripts/deployment/backup/{b2_field_host,b2_field,b2_field_db,b2_field_pack,b1_final,b1_transition}, scripts/validation/verify_b2_wi031.py, build/WI-20261213-ATS-{029,031,033,034}, build/WI-20261212-ATS-{001,045,047}/, docs/design/, docs/standards/frontend-standards.md and .agents/skills/react-best-practices/AGENTS.md (stack context, no UI changes)

[OUTPUT CONTRACT]
Use test and create-wi-evidence-pack skills as announced. deliverables/user/WI-20261213-ATS-037-summary.md (Korean), deliverables/agent/WI-20261213-ATS-037-evidence-pack.md (English). Use build/WI-20261213-ATS-037 for scratch. Report material findings as they arise.

[TRACEABILITY REQUIREMENTS]
Preserve test failures, list commands and identities, limitations, rollback and follow-ups. Use project conventions, no secrets or private paths in reports.
