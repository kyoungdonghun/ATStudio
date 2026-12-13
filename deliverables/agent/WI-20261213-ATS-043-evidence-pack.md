# Evidence Pack for WI-20261213-ATS-043

2026-12-13 KST · PG · [Handoff](WI-20261213-ATS-043-handoff.md) · [REQ](../user/REQ-20261213-ATS-006.md) · [Summary](../user/WI-20261213-ATS-043-summary.md)

## Summary

Prepared four trial-only policy inputs and two static, escaped HTML pages in a private review area. No publication, final consent collection or production action.

## Scope and DoD

- [x] Require the WI007 source snapshot, a candidate opening date and the existing approved contact. Preserve source copies.
- [x] Apply the additional user decisions with explicit distinctions for trial licenses, optional consent, pilot members, communications and closure.
- [x] Compare exact bytes, Unicode lengths, version pins, visible page text, publisher fields and mobile width. Avoid external resources and script.
- [x] Identify residual facts and controls outside this WI. The output is marked `REVIEW_ONLY` with no authorization token.
- [ ] The operator must finalize timing, validate the actual release environment and independently approve the rendered content before publication. The rehearsed date does not open the site.

## Reference documents

PG privacy review under `.claude/config/context-injection-rules.json`. Inputs from the WI043 handoff.

| Tier | Documents |
|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md |
| 1 | docs/policies/{security-policy,quality-gates,access-control-policy}.md |
| 2 | AGENTS.md, docs/index.md, .agents/skills/react-best-practices/AGENTS.md, docs/adr/ADR-20261212-001-b2-trial-membership.md, docs/ui, docs/design, src/main, frontend/src, scripts/validation |
| 2 | REQ-20261213-ATS-003 to 006 including user amendment, WI-20261213-ATS-029/032/033/038/039, [WI007](WI-20261212-ATS-007-evidence-pack.md), REQ-20261212-ATS-001 and WI-20261212-ATS-008 to 010 |

## Evidence pointers

- `scripts/deployment/b2_policy/prepare.py` reads the exact private WI007 ZIP only, with size, SHA-256, CRC and ordinal checks. No extraction to a public directory. Only sources 01–04 are loaded. No actual operator information is embedded in source. Re-read the original HWP digests in WI039. The service and approved business values in notice article 1 were compared to the original private extraction.
- `scripts/deployment/b2_policy/test_prepare.py` uses literal synthetic markup and the verified local source when available. On a different checkout the six private tests must run with the approved source before any decision. A skipped test proves nothing about the release.
- The review output is isolated below the ignored directory `build/WI-20261213-ATS-043/review-yu0pan8m/`. This supersedes `review-u6_1blux` locally with the business anchor, precise telephone collection scope and provider section title. Each execution creates a new directory and does not modify prior artifacts.

| File | Characters | UTF-8 bytes | Role |
|---|---:|---:|---|
| 01-terms.txt | 20,316 | 47,698 | Required terms, publisher fields and trial override, including all original article 10 and 21 text |
| 02-notice.txt | 9,575 | 22,040 | Separate notice, provider uses, data handling, controls and contact |
| 03-privacy.txt | 1,153 | 2,677 | Required signup collection and use |
| 04-marketing.txt | 654 | 1,480 | Optional preference exercise, no advertising email delivery |

`review.json` holds only the trial date, labels, SHA-256 commitments, measurements, review state and checks outstanding. The operator must independently confirm the reviewed digest. Never use that report alone as proof of approval. No automatic deployment interface was added.

Only `public/terms.html` and `public/privacy.html` are candidates for exact static routes `/trial/terms` and `/trial/privacy` respectively. The business disclosure anchor is `/trial/terms#business`. Both are self-contained, use escaped UTF-8, disable scripts and external resources, and link only to home, each other and their own page top. Do not serve the enclosing directory. The plain text of each page can be compared as `#policy-text.textContent` without trimming the final newline.

## Content reconciliation

- Trial creation and internal review only, no public posting, delivery, advertising, third-party Content ID action, real charge, formal license or carryover. Separately acquired rights remain intact. Pre-existing pilot memberships require renewed terms before further use. Preserve expiry and remaining usage, with earlier termination at withdrawal or trial closure. Notify closure in advance by service announcement and member email. Fresh registration for formal opening.
- The publisher and official mailbox come from approved section 1 of notice 02. No fictitious mail-order registration number. The service requires a personal telephone. No optional company telephone at signup or profile changes. WI044 and WI045 cover enforcement and links separately. The private review assumes that implementation will pass.
- `UtilService.java:249–255` and `service/auth/OAuth2Service.java:66–70` disable B2 social sign-in. `TrialConsent.tsx:110–158`, `B2TrialService.java:151–180` and `CampaignAudience.java` separate mandatory consent from the optional preference. A value of zero for `APP_CONSENT_POLICY_MARKETING_VALID_DAYS` does not disable delivery. Keep `APP_MAIL_CAMPAIGNS_DISPATCH_ENABLED=false` and independently check outstanding delivery paths. Authentication, billing test and administrative notices have separate paths. Do not infer that a closure email has been scheduled.
- `TossBillingProvider.java:260–282` uses order and customer references and can include customer email and name. The notice distinguishes actual email, transaction test identifiers, iwinv hosting/backup, NCP SENS delivery and the official Gmail mailbox. No external Content ID transfer. No claim of actual LIVE processing or contractual classification beyond supplied facts.
- `B2TrialRecords.java:34–131,190–211`, `B2TrialFiles.java`, `B2TrialExclusions.java` and `B2TrialErasureService.java` separate access denial, operational deletion, unresolved billing reconciliation, file cleanup and independent restore exclusions. An exclusion record prevents reuse and does not physically erase earlier backups. The notice avoids promising physical erasure in seven days.
- Per MA-provided host observation, access logging records time, method, status, bytes and processing time. `TrustedClientIdentityResolver.java:27` processes the connection address. The journal configuration alone does not establish a maximum for every copy. No remote observation was made by PG.

## Commands and results

```powershell
git check-ignore -- build/WI-20261213-ATS-043/review-probe
python -I -B -S scripts/deployment/b2_policy/test_bind.py
python -I -B -S scripts/deployment/b2_policy/test_prepare.py
python -I -B -S scripts/deployment/b2_policy/prepare.py --effective 2026-12-13
```

- The first in-memory render stopped on the marketing closure expression because the role gate expects an exact phrase. Updated the sentence, then reran checks without bypassing the gate. No final materials were written by that attempt.
- All 9 WI039 binding tests and all 10 WI043 checks passed with no skips. Verification included date rejection, changed source, hostile markup, path restrictions, no hidden draft sections, retention and license limits, issuer and contact agreement, stable byte-for-byte reproduction, changed-date invalidation, withheld approval, and exact three-role environment mapping in memory. No policy values were applied to the service process.
- Offline headless Chrome via local Playwright, JavaScript disabled, service workers blocked, requests aborted and counted. For each of the two HTML byte strings, use `page.setContent` at widths 1366 and 360, height 800. Compare `#policy-text` to 01/02 without normalization, check the business anchor, three internal links, no script/image/iframe/form/link tags and document scroll width within viewport. All four passed with zero requests. No actual phone, running website, proxy or external provider was used.
- Private names, addresses, mailboxes and populated review bundles were kept out of tracked code and evidence. The rehearsal stored no real credentials. No application, server, scheduled job, user record or Git index changes by this WI.

## Risks, rollback and follow-ups

Use the actual opening date in KST when known and recheck all commitments and issuance versions after any change. The explicit date argument here is a rehearsal. Before publication recheck external provider handling, including the mailbox, subprocessors and transfers, the log and backup retirement procedure, mailbox cleanup, the independent exclusion ledger, recovery quarantine and actual trial-end communications. Keep exceptional retention conditional on a separate basis and minimum scope. Determine actual product and vendor behavior from operator evidence. This work does not provide legal certification.

Withhold or supersede the generated candidate to roll back. No published state was changed. WI046 and WI047 should confirm the new candidate, the distinction between 02 and 03, the exact static endpoints and anchors, no optional company telephone, and no promotional sends.
