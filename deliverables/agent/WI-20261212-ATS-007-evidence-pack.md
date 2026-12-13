# Evidence Pack for WI-20261212-ATS-007

2026-12-12 KST. Owner DocOps. [Handoff](WI-20261212-ATS-007-handoff.md) · [REQ](../user/REQ-20261212-ATS-001.md) · [Summary](../user/WI-20261212-ATS-007-summary.md)

## Scope and outcome

- [x] Re-extract and compare both supplied HWP BodyText streams against the earlier review without writing either HWP or historical evidence.
- [x] Produce private Korean drafts for TEST terms, privacy notice, required collection/use, optional email marketing, the five checkout acknowledgments, and an internal review sheet.
- [x] Preserve the latest article 10(5), treatment of prior lawful postings, full refund exception and unrelated clauses. Separate internal instructions and checkout guidance from customer terms.
- [x] Record the approved trial cutoff, re-enrollment and existing pilot pass conditions in the review copies and REQ.
- [ ] Retention exceptions, operational procedures, effective dates, publication and enrollment remain separate. No cloud changes, personal data collection, legal certification or external messaging.

## Reference documents

DocOps assignee per `.claude/config/context-injection-rules.json` and WI007 handoff.

| Tier | Pointers |
|---|---|
| 0 | docs/standards/core-principles.md, documentation-standards.md, development-standards.md and glossary.md |
| 1 | docs/policies/security-policy.md and quality-gates.md |
| 2 | docs/index.md, REQ-20261212-ATS-001, WI-20261201-ATS-008, WI-20261203-ATS-002, WI-20261025-ATS-010, build/WI-20261025-ATS-010/extract_hwp.py, src/main/resources/seed.sql, frontend/src/pages/auth/SignupPage.tsx, config/ConsentPolicyProperties.java |

## Evidence pointers and method

The source path names remain in the historical private extractor. Body text, contact details, business details and populated review copies are excluded from version control. `build/WI-20261212-ATS-007/` contains only local working copies and receipts for this review. A byte-identical copy of the old extractor writes relative to its own directory. The review generator operates on the ignored text extracts. No historical files were regenerated in place.

```powershell
git check-ignore -- build/WI-20261212-ATS-007/review
python -I -B build/WI-20261212-ATS-007/extract_hwp.py | Out-Null
python -I -B build/WI-20261212-ATS-007/prepare_review.py
```

Reproduction overwrites local generated drafts. Save any later reviewer edits separately before rerunning. Only use the existing local private working copy. Do not upload extracted contents or the private generator.

| Input | SHA-256 | Result |
|---|---|---|
| Terms HWP | d06e40aa353803a92eab6b7735ee56b75abfb9fdb5d570a978e54f81c5cf71f2 | 302 paragraphs, only ordinal 95 changed versus earlier 61e88cf3… copy |
| Privacy HWP | 4ae793c30091c19865e5cf9786c7a90bc340696c64e263274b3d65a782fe9faa | 323 paragraphs, prior HWP digest and text identical |

Both HWP digests were compared again after processing. The private `review-checks.json` stores UTF-8 byte counts and content hashes, and maps altered paragraph ordinals. The generator checks all 31 terms article headings including 20-2, 17 notice articles, exactly five checkout boxes, the TEST-only scope and external CID exclusion, legacy refund/example and vendor removal, and key intact clauses. No public contact data was added to this evidence.

### Private revision and packaging checks

- The current `review/ATStudio_B2_policy_review_20261212.zip` is 28,459 bytes, SHA-256 `1dd918fb193a6d795c156a1cfb1200ebcac66fc5e66f6d99045eae0177455722`. Gradle clean may remove all local copies. Preserve a private copy outside the build directory before cleaning.
- Generated in a fresh ignored directory, checked against the previous copies, then copied only the five changed drafts, current receipt and ZIP to the review locations. Draft 05 is byte-identical. The generator retained 273 original terms paragraphs and 210 privacy paragraphs unchanged. A fresh ZIP read verified all six UTF-8 Korean relative filenames (01 to 06), no paths or extras, CRC, original bytes and SHA-256 against the receipt. The review directory contains exactly the six files and one archive. The prior archive and six drafts remain outside it, including `history-before-business-field/` and `verified-03/`. Both prior receipts and archives also passed validation. No tracked files exist under the private working directory.
- The 01, 02 and 03 texts describe a single field for company name or industry. `SignupPage.tsx` accepts that one value as `companyName`, `RegisterProfileValidator` requires a nonblank business input, `RegisterRequest` bounds it, and `UserService` stores it in `User.companyName`. Company telephone is a separate optional field. The approved contact matches across 01 to 04. Internal 06 flags service-screen business disclosures under terms article 22(5) for pre-release verification. No placeholder business details were invented.
- Assertions on 01–04 checked the earlier-of cutoff, destruction and exceptional separation without embedding the pilot participant count or superseded undecided-cutoff wording. 01–03 require fresh registration at formal opening. 01 keeps existing pilot grants until their original expiry, subject to review of the new conditions before use, with earlier termination at withdrawal or trial closure. No paid carryover. 04 distinguishes stopping marketing use from the handling of exception records. 06 identifies the checks still needed on actual enforcement and backups.

### Reconciliation

- Article 10(5) verbatim. The revised source describes evidence review, Content ID exception requests and external platform uncertainty. Continued posting is read with articles 10(6–9), 16, 21(9) and the separate second acknowledgment. No new grant covers reuse or redistribution. TEST authorizes trial creation and internal review only. No external posting, delivery, advertising or CID forwarding. No retroactive withdrawal of independently acquired rights.
- Articles 9/14 reflect three scopes for each of two member types. Custom composition is separate. Article 20-2 retains distinct consent for recurring billing, price increase and conversion. Article 21 keeps the 7-day rule independent of annual termination. The 999000 − 3 × 99900 = 699300 example agrees with the BUSINESS PREMIUM seed price. No blanket periodic January/July notice was added. Adverse changes use the 30-day HWP notice, separate from any internal D−31 preparation.
- Source cross-check under src/main/java/com/atstudio/atstudio includes dto/user/RegisterRequest, common/validation/RegisterProfileValidator, service/UserService, entity/User, service/DownloadService, dto/license/LicenseResponse, service/payment/provider/recurring/TossBillingProvider, service/campaign/CampaignAudience and config/ConsentPolicyProperties. Per WI008, age 14+ is intended as a self-declaration without birth date. Feature execution is outside WI007. Verify whether optional business phone storage is retained or omitted before approval.
- Withdrawal currently removes likes, downloads and licenses and disables the account while clearing its refresh token. It does not prove identity deletion. The confirmed trial rule requires destruction at the earlier of withdrawal or trial closure. Only records with a separate preservation basis may be kept separately for the required scope and duration. The exception inventory, handling of backup expiry and restoration, and actual erasure checks are outstanding. Marketing validity default 0 does not expire automatically. Consent validity and retention of withdrawal evidence must be addressed independently. No arbitrary additional retention period was assumed.
- UI policy versions include the label plus a SHA-256 of the approved body. Only terms, signup collection/use and optional marketing belong to that three-document handshake. The full privacy notice is separate. The review copies cannot be activated without final review.

### Public corroboration checked during drafting

- [Personal Information Protection Act §15](https://www.law.go.kr/lsLinkCommonInfo.do?lsJoLnkSeq=1029334879), [§21](https://www.law.go.kr/lsLinkCommonInfo.do?chrClsCd=010202&lsJoLnkSeq=1029334901) and [§30](https://www.law.go.kr/lsLinkCommonInfo.do?lsJoLnkSeq=1006185717) inform the distinction between consent, notice and destruction.
- [E-commerce Enforcement Decree §6](https://www.law.go.kr/LSW/lsLinkCommonInfo.do?lsJoLnkSeq=1018638379) applies specified periods to covered transaction records only. The draft separates display/advertising, contract/withdrawal, payment/supply and complaint/dispute categories from test and preference records.
- [Privacy portal](https://www.privacy.go.kr/front/contents/cntntsView.do?contsNo=341) corroborates dispute and police contacts. [Toss TEST guide](https://docs.tosspayments.com/guides/v2/get-started/environment) distinguishes simulated approvals. [Toss](https://pages.tosspayments.com/terms/homepage/privacy/policy-250115/), [Naver Cloud](https://www.ncloud.com/support/notice/all/2338) and [iwinv](https://www.iwinv.kr/) corroborate names only, not an individual contract or legal data-flow classification.

## Risks and rollback

Withhold these drafts from public access. Resolve open fields and reconcile implementation before enrollment. Avoid transmitting the private operator facts to version control, external reviewers or browser logs. A rollback consists of withholding or superseding only generated private drafts. No runtime, HWP, source consent configuration, customer account or recipient list was changed.
