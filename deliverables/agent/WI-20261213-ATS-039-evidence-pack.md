# Evidence Pack for WI-20261213-ATS-039

2026-12-13 KST · PG · [Handoff](WI-20261213-ATS-039-handoff.md) · [REQ](../user/REQ-20261213-ATS-006.md) · [Summary](../user/WI-20261213-ATS-039-summary.md)

## Summary and scope

- [x] Recheck the private source pair, six-file review package, B2 terms and selected implementation against prior decisions.
- [x] Bind three synthetic Korean documents, pin the separate notice and test the signup, reconsent and checkout journeys locally.
- [x] Identify the changes and business decisions affecting publication. Record new user decisions separately from the tested version.
- [ ] Final bodies, actual posting date, notice access, company-phone and marketing controls, provider settings and live verification require follow-up. No publication or deployment approval here.

## Reference documents

Context from WI039, selected using `.claude/config/context-injection-rules.json` for PG, privacy and policy alignment.

| Tier | Inputs |
|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md |
| 1 | docs/policies/{security-policy,quality-gates,access-control-policy}.md |
| 2 | AGENTS.md, docs/index.md, .agents/skills/react-best-practices/AGENTS.md, docs/adr/ADR-20261212-001-b2-trial-membership.md, docs/ui, docs/design, src/main, frontend/src, scripts/validation |
| 2 | REQ-20261212-ATS-001, WI-20261212-ATS-007 to 010, REQ-20261213-ATS-003 to 006, WI-20261213-ATS-029/032/033/038 and handoff pointers |

## Evidence pointers

At local HEAD `0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81` with in-progress work. No application, existing test fixture, private draft, production or historical evidence edits. New files in `scripts/deployment/b2_policy/` are `bind.py`, `test_bind.py` and `rehearse.py`. Output is local and ignored under `build/WI-20261213-ATS-039/`.

Both HWP source SHA-256 values matched [WI007](WI-20261212-ATS-007-evidence-pack.md) on disk. The review ZIP matched the recorded SHA-256 and all six flat file entries passed CRC and direct byte comparisons. The single approved address matches across 01 to 04. No copy is embedded here. The source HWP files, generated drafts, labels and final production body hashes are distinct.

| Input | Actual binding or evidence |
|---|---|
| 01 terms, 46,662 UTF-8 bytes | `terms`, `TERMS_OF_SERVICE`. Trial creation and internal review only. No publication, delivery, advertising or external Content ID submission. Preserve the original pilot expiry subject to reconsent and the earlier cutoff. Effective date remains a draft field on line 352. |
| 02 privacy notice, 25,071 bytes | Independent full notice. 01 and 03 do not replace it. Multiple open fields at lines 125–305. No separate notice in the three-key capability. Check discoverability and a durable public route through the exact B2 proxy, which currently restricts routes in `scripts/deployment/b2_nginx.py`. |
| 03 required collection/use, 2,391 bytes | `privacy`, `PRIVACY_COLLECTION_AND_USE`. Lines 18, 24–25 exclude optional company telephone from required consent. Prior `SignupPage.tsx:197` sends it, and `UserService.java:110,173,284` has persistence paths. Review server and browser behavior together. |
| 04 optional marketing, 1,798 bytes | `marketing`, `MARKETING`. Lines 8 and 12 require review. A validity duration is independent of consent choice, suppression and erasure. |
| 05 checkout and 06 operator sheet | Exclude both from binding. All five checkbox texts in 05 match `frontend/src/pages/subscriber/SubscriptionPaymentPage.tsx:35–39` exactly once. B2 labels them as sales previews, states the internal-use limit and excludes continuation of external posts at lines 698–710. Next billing and cancellation information appear in that component. No inference of real charges or rights. |

`ConsentPolicyProperties.java:31–53` emits `label@sha256(UTF-8 text)`. `UtilService.java:116`, `UserService.java:501–527`, `B2TrialService.java:164`, `SignupPage.tsx:442+`, `TrialConsent.tsx:137+` and `frontend/src/config/appMode.ts` connect capabilities, signup and existing-user acceptance. The private environment uses `APP_CONSENT_POLICY_BIND_AT_SIGNUP=true`, `APP_CONSENT_POLICY_MARKETING_VALID_DAYS` and the three prefixes in the table under `APP_CONSENT_POLICY_`, each with `_TEXT` and `_VERSION`. Supply only the label as the version. Never print the environment.

`bind.review` expects four exact UTF-8 byte bodies keyed by terms, privacy, marketing and notice, three labels, an external contact, ISO date and marketing days. Independently review the body, then pin the returned digest outside the generator. `bind.bind` rechecks that commitment before returning the eight private values in memory. `bind.verify_public` compares the actual capability object and plain notice bytes to that manifest. Shape checks and keywords cannot establish business or legal approval. The synthetic fixture uses a self-computed test digest and a 30-day test value only. Neither is a deployment input.

## Commands and results

```powershell
git check-ignore -- build/WI-20261213-ATS-039/
python -I -B -S scripts/deployment/b2_policy/test_bind.py
python -I -B -S scripts/deployment/b2_policy/rehearse.py
```

The browser rehearsal depends on the private, hash-pinned WI029 fixture and artifacts in the original local workspace. It stops on changed inputs. The unit tests are standalone.

- 9 unit tests passed, including digest, notice, role, date, contact, label, extra-document, draft, interpolation and public-response checks.
- Run `local-hvjd_kmw/b2-20261213110804` returned 0. The rehearsal verified the pinned WI029 JAR, all 751 application classes and B2 marker, and 152 matching UI assets. Offline Gradle passed. Browser evidence is under the run's nested `build/WI-20261212-ATS-014/b2-20261213110804/`. Use aggregate receipts only.
- Desktop monthly and emulated mobile annual Chrome passed. Three Korean test bodies matching review character lengths reached the API and signup UI byte-for-byte after UTF-8 encoding. All version pins matched. Signup submitted mandatory terms and privacy versions. Marketing was declined on desktop and selected on mobile. The fixture checked the mandatory stored versions, the selected marketing record and its absence on refusal. Prior-member reconsent sent the expected mandatory versions and no marketing grant. Checkout enforced five mandatory confirmations. Synthetic lifecycle checks covered two accounts, two mock charges and zero extra charges. External mail count was zero. Owned listeners 19412 and 19413 closed.
- This test used the matching classes in a local Spring fixture, a synthetic database and provider doubles. It did not launch the production JAR as a service, verify a real phone, post the notice, establish final policy text, access a remote service or send a payment or mail.

## New decisions, risks and rollback

After the above baseline, the user approved the operator fields in article 1 of source 02 and the established official contact for display. There is no mail-order registration number. Do not create one. Set notice and effective dates to the actual opening day. Announce the closing date beforehand and notify members by email. Stop collecting optional company telephone numbers and suppress promotional delivery. Preserve authentication, transaction and administrative notices. Earlier trial rights, privacy cutoff, new registration upon formal opening and existing pilot expiry decisions remain in force.

Implement these decisions in the next assigned WI, then reconfirm version pins, the full notice route, field rejection and delivery controls with the new artifacts. Keep the original review copies private and unchanged. WI042 must distinguish the baseline from the updated candidate. Withhold the binding or discard its isolated output to roll back. This WI changed no operational state.
