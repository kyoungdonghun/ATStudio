# Evidence Pack — WI-20261220-ATS-109

## Summary and scope

REQ-20261220-ATS-031, original step 17 preparation, re, local Windows MySQL 8 on 2026-12-20. Base main 207627434fa350a8908f9d4eb02d1115a9ce9496 with untracked migration scripts. This is working-tree evidence.

- [x] Reproduce an unsafe acceptance before editing the guard.
- [x] Reject remaining settlement evidence before reservation or copy.
- [x] Exercise corrected synthetic settlement, successful transfer and rollback.

## Reference documents

WI-20261220-ATS-109-handoff.md, predecessor WI-20261220-ATS-103-evidence-pack.md §17 and WI-20261220-ATS-035-evidence-pack.md. MA injection per .claude/config/context-injection-rules.json for re. Tier 0 pointers under docs/standards include core-principles, development-standards, documentation-standards and glossary. Tier 1 quality and security policies and Tier 2 docs/index.md are listed in the handoff.

## Evidence and patch

- src/main/java/com/atstudio/atstudio/service/B2TrialRecords.java lines 146–197 checks unsettled keys and payment evidence. The schema allows independent residual values.
- scripts/sales_migration/project.py lines 160–194 retain the stricter terminal-only policy and reject processing, non-DONE confirmations or transaction IDs and residual key material. Two checks cover missing payments and the reverse order match, including nullable identifiers. The zero-amount BILLING_AGREEMENT exception only waives the required payment. Reservation occurs at line 237.
- scripts/sales_migration/test_rehearse.py test_payment_finalization reviews each mutated snapshot including generators. Eleven refusals cover fingerprint, cleanup timestamp, processing timestamp, confirmation, provider transaction, missing payment, unattached payment, wrong amount, missing transaction, missing agreement and payment on failed order. Each requires source pending, zero launches and no destination folders, reservation or receipt. A finalized refund and zero-value mandate then permit a receipt with no projected payment orders.

## Commands and results

Before patch, inline python -B from scripts/sales_migration ran the first fingerprint case with isolated(), setup(), a refreshed snapshot and transfer(). Output receipt True, assertion against reservation failed. The first reject in the new test reproduces the inputs.

From repository root on fresh loopback random ports with temporary data only

- `python -B scripts/sales_migration/test_rehearse.py -v Rehearsal.test_drift_and_success Rehearsal.test_rollback` passed 2/2 in 53.964 s.
- `python -B scripts/sales_migration/test_rehearse.py -v Rehearsal.test_payment_finalization` passed 1/1 in 30.257 s. After isolating the unattached payment from missing DONE evidence, rerun passed 1/1 in 23.485 s.

## Risks, rollback and follow-up

The harness seeds closure, head and retirement claims. No Java closeTrial invocation, live erasure, external reconciliation, release or production readiness is established. Only frozen exclusive synthetic sources were exercised. Historical scripts/sales_isolation/pack.py line 25 expects 287d3177… while current project.py LF SHA-256 is a440189ede1a60df3b0278a384987d18f9f42edd0011a6cd09ce04775ad092ff. Historical pins and packages were left intact. A new package needs independent review. To withdraw, revert only the guard hunk and new test method and hold projection. WI-112 should retain the closure-to-transfer integration gap and external approval boundaries.
