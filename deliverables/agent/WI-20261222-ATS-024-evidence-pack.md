# Evidence Pack · WI-20261222-ATS-024

## Summary

Rebuilt the two offline WI018 kits from the isolated candidate based on 2076274. [Summary](../user/WI-20261222-ATS-024-summary.md).

## Scope / DoD Check

- [x] Verify PC and VPS kit pins against Git index blobs and rebuild both archives.
- [x] Keep sales rehearsal infrastructure outside the selection and identify optional dependencies.
- [x] Run the offline worker, B2 notice and adapter checks.

## Reference Documents (Tier 0-2)

[Handoff](WI-20261222-ATS-024-handoff.md) for qa-integ, integration review under .claude/config/context-injection-rules.json.

| Tier | Pointers | Purpose |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope, quality and evidence |
| 1 | docs/policies/{security-policy,quality-gates}.md | Offline review boundaries |
| 2 | docs/index.md, [REQ](../user/REQ-20261222-ATS-008.md), [WI018](WI-20261222-ATS-018-evidence-pack.md) | Selection and archive identities |

## Evidence Pointers

- scripts/nhn_mail/package_kits.py and .gitattributes preserve five mixed-ending inputs. The final blank line of vps_smtp.py is part of its pin and remains visible to Git whitespace checks.
- scripts/nhn_mail/pc_candidate.py loads the exact scripts/validation/sales_pc/pc_mail.py relay. The latter also defines legacy SENS operator functions. The NHN adapter uses the relay, digest, guard and event marker functions. Its test imports test_pc_mail.py for synthetic MIME. No other sales_pc files were selected.
- scripts/nhn_mail/README.md and trial_test.py document and check the separate sales prerequisite. scripts/deployment/b2_policy/{nhn_review,test_nhn_review}.py cover a review-only notice.

## Commands & Outputs / Tests

Windows offline candidate, repository root, JDK 17 and local pinned Jackson cache.

1. `powershell -NoProfile -File scripts/nhn_mail/build.ps1 -OutDir build/WI-20261222-ATS-010/dist` with empty output, then `python -ISB scripts/nhn_mail/package_kits.py`. PC.zip SHA-256 e91ab5b9ca1c0a613d7b11f7bcf02e1fbbe2988bd79b0d863bb78d4f8cab3e8b and VPS.zip 95099e4c1822be267ee86f5713a5b9a534f535b94101bdb5f0cec789eb96325d match WI018. SHA-256 of each raw `git show :<path>` blob matched COMMON and FILES.
2. `powershell -NoProfile -File scripts/nhn_mail/test.ps1` passed 111 offline frames and negative checks.
3. `python -B -m unittest discover -s scripts/deployment/b2_policy -p test_nhn_review.py` passed 3. `python -B -m unittest scripts.validation.sales_pc.test_pc_mail` passed 8.
4. `python -B scripts/nhn_mail/trial_test.py` skipped all 10 checks because edge.py and rehearse.py are absent.
5. `python -B -m unittest discover -s scripts/nhn_mail -p 'test_*.py'` passed 111 in 113.758 seconds, including execution of both extracted kits.

## Risks / Rollback

These checks establish local fixture behavior only. The separate sales rehearsal, actual provider delivery, operational integration, scheduling and payments remain outside this check. Withdraw the candidate as a unit and retain prior immutable evidence and claims. No downstream WI.
