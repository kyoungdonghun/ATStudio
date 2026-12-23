# Evidence Pack: WI-20261219-ATS-035

## Summary

On 2026-12-19 KST, pg reviewed the sales candidate on local main 2076274 plus the existing worktree. The member download service now checks the current subscription period against the accepted purchase, including requests made by administrators.

## Scope / DoD Check

- [x] Reproduced eight missing rejections in the candidate evidence service. Some callers already filtered by member or active status. The unit cases establish service-level gaps. The default HTTP denial remained in place throughout.
- [x] Reject a mismatched owner, deleted user, inactive status, changed plan ID, billing cycle, period dates or quoted next date. Only a settled positive KRW SUBSCRIBE order can qualify. Pending renewal and upgrade models need separate decisions.
- [x] On repeat, compare frozen scope, versions, plan, customer class, dates, recording digest and ISRC. Reject a different generation under the same order and conflicts between old and new periods. A renamed title leaves prior evidence intact. Preserve one license and one quota event across ordinary repurchase.
- [x] No changes to HTTP contracts, B2 rules, payment calculations, existing data or deployment. No Git writes or external actions.

## Reference Documents (Tier 0-2)

[Handoff](WI-20261219-ATS-035-handoff.md) for [REQ013](../user/REQ-20261219-ATS-013.md). Assigned pg, independent review and regression.

| Tier | Injected references |
| --- | --- |
| 0 | docs/standards/core-principles.md, development-standards.md, documentation-standards.md and glossary.md |
| 1 | docs/policies/security-policy.md and docs/index.md |
| 2 | WI027–033 summaries and evidence, particularly [entitlements](WI-20261219-ATS-027-evidence-pack.md), [acceptance design](WI-20261219-ATS-030-evidence-pack.md) and [original proof implementation](WI-20261219-ATS-033-evidence-pack.md). docs/design/, docs/ui/, src/ and frontend/ contracts. WI034 and WI036 retained the license response shape. |

## Evidence Pointers

Java paths below use com/atstudio/atstudio under each source root.

- src/main/java/service/DownloadService.java, line 76. Scope the admin change to the member route with candidate evidence present. Other admin operations retain their prior rules.
- src/main/java/service/LicenseEvidence.java, lines 14–24. Internal grant carries the locked terms for comparison.
- src/salesCandidate/java/service/SalesLicenseEvidence.java, grant at line 37, record at 79 and history at 127. Bind the order and current subscription before issuing. Keep historical reads independent of current entitlement.
- src/salesCandidate/resources/sales-license-evidence.sql, lines 30–33. Require an existing order period, unique license/order pair and valid date interval. Load sales-order-evidence.sql first in a disposable schema.
- src/salesCandidateTest/java/service/SalesLicenseEvidenceTest.java, lines 75–270. H2 MySQL mode using both candidate SQL files and synthetic payment rows. Mocked JPA repositories and storage in download and detail service tests.
- src/test/java/controller/LicenseControllerTest.java, lines 89–100. MockMvc detail authorization with mocked service.

## Commands & Outputs

~~~powershell
.\gradlew.bat --offline -PsalesCandidate=true test --tests '*SalesLicenseEvidenceTest' --console=plain
.\gradlew.bat --offline -PsalesCandidate=true test --tests '*SalesLicenseEvidenceTest' --tests '*LicenseServiceTest' --tests '*LicenseControllerTest' --tests '*DownloadServiceTest' --tests '*SalesCandidateTest' --console=plain
~~~

## Tests

- Before the fix, three existing cases passed and eight new cases failed because no exception was raised for a changed start, end, cycle, expired status, foreign subscription owner, renewal, upgrade or changed rights on repeat.
- First focused regression passed 69 cases. After adding schema protection, period overlap checks and additional access cases, the final run passed 75 in 41 seconds at 22:26 KST. XML suite counts were SalesLicenseEvidenceTest 17, LicenseServiceTest 7, LicenseControllerTest 7, DownloadServiceTest 11 and SalesCandidateTest 33. No failures, errors or skipped cases. The later run includes the earlier coverage.
- The coordinator separately reported an interim local Spring/MySQL 8.0.45 check around 22:25 KST with the foreign key, a synthetic subscription and order marked DONE, quote, consent and period. Calling record twice and reading history produced one proof. This was a service check against an interim candidate JAR. No real purchases or original transfers took place.
- The coordinator also verified DownloadService directly using classes extracted from the interim 22:25 sales-candidate JAR, the original Spring initializer, JDK 17 and a fresh MySQL 8.0.45 schema with 52 base and five candidate tables. The fixture had a synthetic SUBSCRIBE order injected as DONE, a corresponding period and a local three-byte file. No provider was involved. With no ISRC mapping, the request was denied and the transaction rolled back. There were zero licenses, zero track_downloads rows and no increase in the track counter. After mapping the ISRC and digest, both service reads matched the fixture. A single history entry remained and the counter increased once. Renaming the track preserved the original proof title. LicenseService denied a different user access to the proof. No web download was attempted and the download switch stayed off.

## Risks / Rollback

Sales release remains on HOLD. Default download denial remains unchanged. Changes in evidence or overlapping periods require reconciliation. No automatic correction, refund, renewal or historical backfill. The fixture does not establish transfer completion, immutable media after HTTP handoff, live provider behavior or operational access. Keep delivery closed. To roll back, revert only WI035 hunks and rebuild an isolated fixture with matching schemas. Preserve all prior work and real evidence.

## Final verification appendix

On 2026-12-19 the coordinator (MA) repeated the service checks for rollback, quota, frozen title and same-period repeat using the final candidate JAR classes, original Spring initializer and isolated temporary MySQL with 52 base tables, five candidate tables and seed data. At 22:32:56 KST, two synthetic accounts logged in over loopback HTTP. The owner's license GET returned 200 with the original title. The same ID returned 404 for the second account. Original GET and payment consent POST each returned 403. No real media or payments were involved.

MA reported 259 backend tests in 23 suites with zero failures, errors or skips and both builds passing. WI036 reported 320 frontend passes across 12 files. These totals include earlier focused cases. Sales release remains on HOLD.
