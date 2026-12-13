---
version: 1.0
last_updated: 2026-12-13
project: ATS
owner: cr
category: evidence-pack
status: stable
dependencies:
  - path: WI-20261213-ATS-042-handoff.md
    reason: Independent baseline review
  - path: ../user/REQ-20261213-ATS-006.md
    reason: Conditional B2 TEST scope
---

# WI-20261213-ATS-042 independent baseline review

**HOLD for WI029 as packaged by WI041.** The archived web release predates the final phone and advertising decisions. This verdict covers the baseline only. [Summary](../user/WI-20261213-ATS-042-summary.md) · [Handoff](WI-20261213-ATS-042-handoff.md) · [REQ006](../user/REQ-20261213-ATS-006.md)

## Scope and references

- [x] Independently checked policy binding, transition and rollback boundaries, packaged bytes, release flags and remaining field conditions. Reported findings to MA for WI046–047.
- [x] Local Windows review on 2026-12-13 KST, main 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 with pre-existing and concurrent changes. Only this pack and its summary were authored by CR. No Git index edits, private inputs, external calls, services, user operations or live effects.

| Tier | Injected inputs per handoff and .claude/config/context-injection-rules.json, cr review, required tiers 0 and 1 |
|---|---|
| 0 | docs/standards/{core-principles,documentation-standards,development-standards,glossary}.md |
| 1 | docs/policies/{security-policy,quality-gates,access-control-policy}.md |
| 2 | AGENTS.md, docs/index.md, React guidance, ADR-20261212-001, REQ003–006, WI029/032/033/038–041 dated 2026-12-13, enrollment, backup observation and restricted-mail guidance. WI043–045 are separate revisions. |

## Findings and release conditions

1. **Policy and account controls.** [WI039](WI-20261213-ATS-039-evidence-pack.md) demonstrated synthetic text only. The archived SignupPage-jR5tW3B9.js still contains the optional company-phone input. The packaged UserService contains getPhoneCompany and phoneCompany and lacks the later companyPhoneForWrite guard. The packaged CampaignService lacks blockedInTrial. Rebuild and independently match the application, UI, sender JAR and backup checks. Use the actual opening day for posting and effect, approved operator and contact, no registration number, internal trial use only, and the existing pilot expiry after reconsent. Verify three live policy versions and the two public pages separately. [bind.py](../../scripts/deployment/b2_policy/bind.py) lines 94–109 compare the plain notice. Verify the HTML digest and extracted text before comparing to the plain body.
2. **Delivery.** [runtime.py](../../scripts/deployment/b2_release_check/runtime.py) lines 63–73 and 133 select application recipients and disable all campaign dispatch. The [relay](../../deploy/single-vps/restricted-mail/relay.py) lines 60–62 and 227–234 accepts operational types including advertising type 25 under the same policy. This is a permission boundary, with no observed send. Check the replacement's advertising refusal and allowed authentication, billing and administrative notices together. CampaignMailContent.java lines 9–14 has policy-change subjects and advertising. CampaignAudience.java lines 64–69 excludes pending reconsent. Confirm an appropriate advance closure notice, recipient coverage and email path before relying on campaign delivery. Keep quotas, all reservations, sender routing, credential custody and the approved audience independently verified. The mail limit is pending with MA.
3. **Data and rollback.** [WI040](WI-20261213-ATS-040-evidence-pack.md) exercised synthetic shadows. [guard.py](../../scripts/deployment/b2_data_transition/guard.py) lines 103–146 normalize away AUTO_INCREMENT. Compare next IDs separately on the fenced copy. Check all original rows, complete media including unreferenced files, exact release and service configuration, both roster commitments, KST usage and protected ledger custody. Require one writer, no pending work or restart, a separate shadow and the 44/46/49/49/52 migration sequence. [PilotMaintenance.java](../../scripts/deployment/b2_enrollment/PilotMaintenance.java) consumes the claim before enrollment. Require VERIFIED_30 plus the independent sealed ledger and shadow comparison. The callable bridge does not provide a host launcher or fence.

## Field provenance

MA supplied aggregate read-only observations for 11:04–11:17 KST on 2026-12-13. CR had no host access. WI038 pins and services remained unchanged. B1 MySQL 8.0.46 matched the normalized 43-table schema with 520 columns and no schema hooks. MA reported a Seoul JVM and UTC database session, 210 selected and active tracks of 212, inactive 221, no pending storage work, 30 matching grants and no real orders or payment jobs. The existing restricted sender was single-target with the stock unit and no override. The in-memory v2 render preserved eight monitored paths and included two policy routes. No proof of deployed files, nginx validation or reload follows from rendering.

TEST credentials were absent on B1. Host-only encrypted custody is approved and being handled separately in WI048. B2 authority was unprovisioned at observation. [WI038](WI-20261213-ATS-038-evidence-pack.md) verified retrieval and release of the additional recovery point among 15, with restore_verified=False. Reconcile subsequent changes before the final copy. The prior point does not prove a running restore or a new candidate's recoverability.

## Reproduction and results

~~~powershell
python -I -B -S scripts/deployment/b2_policy/test_bind.py
python -I -B -S scripts/deployment/b2_release_check/public_routes.py --check
python -I -B -S scripts/deployment/b2_release_check/test_release.py
python -I -S -B -m unittest discover -s scripts/deployment -p 'test_b2_nginx.py'
~~~

All 9 binding, 6 release and 8 route tests passed. The v2 policy renderer matched. An independent in-memory Python check using hashlib, zipfile and guard matched all five DDL pins and the five [WI041](WI-20261213-ATS-041-evidence-pack.md) commitments under build/WI-20261213-ATS-041 for both ZIPs, both v2 renderers and 01/result.json. Unique names and CRCs passed for 153 web and five sender files. The sender manifest matched both classes and the web JAR with B2 marker and SHA-256 prefix bb81652fbfc0. Inspect BOOT-INF/classes/com/atstudio/atstudio/service in the nested app.jar for the method names above. Three guard.backout_check calls with a consumed claim, changed ledger and unknown claim each refused before querying. Reviewed build/WI-20261213-ATS-040/final.log for both time zones, failure cases and cleanup. CR did not rerun MySQL, browsers, QEMU or the full application suite.

## Rollback and follow-up

Withhold the baseline. Before any claim, exposure or B2 writes, require the intact B1 snapshot, pristine authority, unchanged media and verified prior units and routing under exclusion. The helper only checks part of that evidence. After any claim, seal, ambiguous commit, exposure or write, hold both writers and reconcile database, ledger, erasures, media, queues and external effects. Retain all claims and evidence. Do not automatically restart B1 or replay enrollment. WI046 and WI047 must assess the revised candidate independently.
