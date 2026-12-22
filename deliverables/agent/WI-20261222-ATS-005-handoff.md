[WI HEADER]
WI ID: WI-20261222-ATS-005
REQ: REQ-20261222-ATS-002
Agent: se
Depends On: prior design WI003
Blocks: none
[WI SUMMARY]
Why: Independent NHN Email worker for stage B.
Scope (in/out): Under scripts/nhn_mail/ only. Main.java, Policy.java, build.ps1 and README.md only. Strict bounded single frame stdin/stdout, separate trusted policy from event, pinned recipient/sender/kinds/content/link restrictions. Offline javac build standalone worker + Jackson libs via cached dependencies. Document contract and limitations.
DoD: Local offline tests, no live or backup changes. Coordinate shared contract with peers.
Constraints/Forbidden: No network, real credentials or personal data, Git writes, deployment or schedule changes. No nested delegation.
[ACCEPTANCE CRITERIA]
Functional: WI003 section 2, sender boundary only. Persistent claims and relay wiring deferred to C.
Performance: bounded payloads and deadlines
Quality: safe ambiguous outcomes and synthetic offline tests
[INPUT POINTERS]
Tier 0: docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md
Tier 1: docs/policies/security-policy.md
Tier 2: docs/index.md, docs/templates/eval-report-template.md
REQ/Context Docs: deliverables/user/REQ-20261222-ATS-002.md, deliverables/user/WI-20261222-ATS-003-summary.md, deliverables/agent/WI-20261222-ATS-003-evidence-pack.md
Files: deploy/single-vps/restricted-mail/relay.py, scripts/validation/sales_pc/pc_mail.py
Repro/Logs: Offline local build only.
[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261222-ATS-005-summary.md
Agent-facing -> deliverables/agent/WI-20261222-ATS-005-evidence-pack.md
Handoff Packet -> deliverables/agent/WI-20261222-ATS-005-handoff.md
[TRACEABILITY REQUIREMENTS]
Evidence pointers, tests, limitations and rollback. Use create-wi-evidence-pack.
