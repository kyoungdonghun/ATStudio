# WI-20261124-ATS-016 · Local checkout acceptance
Parent: REQ-20261124-ATS-006. Approved follow-up: local browser and sales candidate checkpoint. Assignee: qa-fe.
Inputs: WI014 browser and WI015 checkout evidence, production sale build, Tier 0 standards.
Run actual local Chrome at desktop and mobile widths against current sales build with synthetic prepared orders. Check TEST, LIVE amount/cadence, LIVE card replacement zero, invalid order blocked; no external provider calls, no deployment. Persist reproducible test and evidence, report counts and cleanup. No git operations.
