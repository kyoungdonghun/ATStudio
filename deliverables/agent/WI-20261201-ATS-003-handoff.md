# WI-20261201-ATS-003 | Restricted on-domain mail validation

Parent: approved REQ-20261201-ATS-002. Assignee: SE/reliability. Use existing project, deployment topology, local mail evidence WI001/002 and configuration before introducing any changes.

Inputs: docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md, docs/policies/security-policy.md, deploy/single-vps/nginx, existing SENS adapter. Preserve deployed pilot availability, privacy, source identity and traceability.

Output: identify the smallest verified test route, required private recipient distinct from production accounts, deployment gates, cost and rollback; prepare and locally test reusable necessary artifacts where possible. No remote mutations or real sends by subagent. Record evidence in WI003. Do not weaken prior credential-environment execution controls. Report blocking dependencies and working alternatives promptly.
