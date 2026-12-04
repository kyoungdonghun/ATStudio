# WI-20261203-ATS-010 · Recover the interrupted pre-transfer capture

REQ-20261203-ATS-002. Depends on the WI009 failed native attempt. The user asked to resolve its consequences as part of the same backup objective. Owner: MA. SE: sales_stack (Java persisted guard/receipt semantics). RE: sales_browser (Python inner/outer evidence reconciliation and tests). Operations: sales_bridge (production provenance, bounded execution and recovery feasibility). No other subsystem changes.

## Inputs

Tier 0: docs/standards/core-principles.md, documentation-standards.md, development-standards.md and glossary.md in docs/standards. Tier 1: docs/policies/security-policy.md. Tier 2: WI009 handoff and native evidence, current REQ, scripts/deployment/backup/online_capture.py and outer_recovery.py, StorageCaptureMailbox.java, active pilot release source and artifact evidence. Reuse existing owner identity and persistent claim conventions.

## Acceptance

- Independently prove transfer never began, readers ended, capture identity and sealed manifest/dump match; retain failure records and last_good. Fail closed for uncertain transfer status, late readers, changed evidence, overlapping claims, or any other capture. Support idempotent reply loss/recovery. Preserve historical success/abort paths.
- Test the observed GROUP_MEMORY_PRESSURE at PINNED and negative cases. A successful recovery is recorded as abandonment, never as a verified backup. Prove Java live path and the outer owner check with a realistic terminated transient entity. Prefer a working route without production interruption or a privilege extension. Address repeated read-pressure if possible without weakening guards.
- Preserve six restore points, live data, secrets and public service. Do not reuse the one-shot elevated grant or start another capture based upon the old claim. No fabricated receipts, direct guard state edits, unapproved extra privileges or production interruption. Clearly distinguish a local fix, live unpin and new verified snapshot.

## Output contract

### Preferred live-compatible path confirmed during inspection

Complete the first transfer of the already pinned capture using the deployed app's existing verified RELEASE protocol. This supersedes implementing/deploying a new Java abandonment command as the primary remedy. The original helper grant stays consumed. Bridge owns native custody, safe source continuity, restricted non-ptrace launch and verification. Stack owns the narrow Python retained-capture completion implementation and memory-pressure-safe data reading/tests. Browser owns independent proof/ledger and tests. Use a new bounded single-use recovery identity, preserve original attempt and raw HOLD, and report a snapshot only after actual remote verification. No second FREEZE, no new DB dump, no new Java rollout. If continuity or resource experiments fail, hold the specific effect and record why. Avoid parallel alternatives in the candidate.

Produce a focused tested patch, installed-release compatibility determination, minimal live activation path with rollback, and an evidence pack and user summary for verified outcomes. Coordinate wire format and file ownership directly. MA reviews the operational boundary before any live change.
