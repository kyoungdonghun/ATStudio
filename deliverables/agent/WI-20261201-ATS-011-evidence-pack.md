# WI-20261201-ATS-011 · Policy and operator routing

Owner: docops. Checked on 2026-12-01 KST in the local ATStudio worktree under approved REQ-20261201-ATS-004.

## Evidence

- The MA checked both original HWP files. Docops checked their paragraph extracts under `build/WI-20261025-ATS-010`. The terms extract covers Article 3 P026–032, Article 20 P171–183, recurring payments P200–205 and marketing separation P239. The privacy draft covers separate advertising consent P056–061, withdrawal P199–204, rights P280–290, and the privacy officer and important amendments P307–319. The source files are the supplied `AT.M_이용약관_최종 확인본.hwp` and `개인정보처리방침_초안_토스페이먼츠.hwp`. The latter still has placeholders for the officer and published contact.
- The sources specify event-driven notice of important privacy changes. No January/July schedule appears in the documents. The user summary separately records the thresholds for the statutory usage/disclosure notification. Applicable population size has not been measured. [Privacy Decree Article 15-3](https://www.law.go.kr/lsLinkCommonInfo.do?lsJoLnkSeq=1029332785)
- The unfavorable terms period starts at least 30 days before effectiveness. Under the recurring-payment rules the consent window for increased prices and free-to-paid conversion is the 30 days preceding the change. The original terms require affirmative consent and a record. The Korean matrix includes changed price, effective date, payment method/cadence, cancellation and its effects. [E-commerce Decree Article 20-2](https://www.law.go.kr/lsLinkCommonInfo.do?chrClsCd=010202&lsJoLnkSeq=1034118783) [Fair Trade Commission guidance](https://www.law.go.kr/LSW/admRulInfoP.do?admRulSeq=2100000265912)
- [Korean notice matrix](../user/WI-20261201-ATS-011-summary.md) gives recipient, trigger, draft and release checks for ordinary and unfavorable terms, price updates, privacy changes, marketing, support, rights and the two operator-only alerts.
- `scripts/deployment/backup/readiness_plan.py` accepts the selected private alias alongside the historical reference. `READINESS.md` documents monitor-side binding. `test_readiness_plan.py` verifies both aliases, invalid and literal addresses, and no activation authority. From repo root, `python -B scripts/deployment/backup/test_readiness_plan.py` ran 12 synthetic tests successfully on 2026-12-01.

## Limits and rollback

The readiness check emits declarations only. Live monitor enrollment, delivery and acknowledgement remain unverified. No member campaign, production routing change, public contact publication or recurring schedule was executed. To roll back the planner, restore its historical alias-only predicate and the accompanying documentation/test change. Retain earlier plans and observations.

Inputs came from the WI011 handoff, the approved REQ, the four Tier 0 standards and the security policy. The MA supplied the original document check and private recipient decision. WI007 implements the transaction and operator transports addressed in the matrix.
