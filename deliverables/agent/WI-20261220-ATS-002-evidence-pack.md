# Evidence Pack: WI-20261220-ATS-002

## Summary

On 2026-12-20 KST, cr reviewed the stage 6 member views independently of WI044 on local Windows main 2076274 with the existing worktree. Candidate calendar dates, session ownership checks, expiry guidance and license evidence were corrected.

## Scope / DoD Check

- [x] Match the local DTO, active-pass query and original license record shape.
- [x] Keep ordinary, pilot and B2 behavior and the paused payment, registration and download gates intact.
- [x] Reproduce mismatches, correct the candidate views and rerun the member suites.

## Reference Documents (Tier 0-2)

See [handoff](WI-20261220-ATS-002-handoff.md) and [approved request](../user/REQ-20261220-ATS-001.md).

| Tier | Pointers | Use |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary,evidence-pack-standard}.md | Local scope and reporting |
| 1 | docs/policies/{security-policy,quality-gates,access-control-policy}.md | Ownership and regression checks |
| 2 | docs/index.md, docs/ui, docs/standards/frontend-standards.md, .agents/skills/react-best-practices, docs/templates/eval-report-template.md, WI030, WI040–045, WI043 summary | Policy alignment and reviewed components |

## Evidence Pointers

- UserSubscriptionService.getMySubscription and UserSubscriptionRepository.findActiveByUser select ACTIVE/CANCELLED through the last paid day. The resulting absence can coincide with further payment retries. UserSubscriptionResponse carries userId and LocalDate. In frontend/src/pages/subscriber/ProfilePage.tsx at matchesSalesSubscription, loadSubscription, fetchMe and the subscription tab, reject inconsistent owners or invalid dates, cycles and status. Display validated Korean calendar dates without browser timezone conversion. Keep retry and refund guidance on the panel when there is no active pass. Failed lookups stay distinct from absence.
- In SalesPeriodGrant.bind the renewal valid_from uses approval in Seoul. SalesLicenseEvidence.record writes e.valid_from and p.ends_on. SalesLicenseEvidence.history returns correction and replacement fields. LicenseDetailPage.tsx around lines 232–256 uses the recorded term, excludes retry gaps and warns when code history is absent. SalesMemberNotice.tsx around line 12 no longer describes a download entry or a bare code as proof of current access.
- ProfilePage.test.tsx around line 485 and LicenseDetailPage.test.tsx around line 128 cover the corrected states. Inspected candidateGate, pricing hold, download history and the list link. Shared terms remain owned by WI001.

## Commands & Outputs

From frontend with installed local dependencies. No package installation.

1. Under TZ=America/Los_Angeles Node parsed 2027-01-31 as Jan 30 at 16:00 local time. Initial Vitest checks for ProfilePage.test.tsx and LicenseDetailPage.test.tsx included the admin profile file and returned 9 failed assertions and 59 passes before fixes. An initial Prettier issue in the new profile test was corrected.
2. With TZ=America/Los_Angeles, node_modules/.bin/vitest.cmd run src/pages/subscriber/ProfilePage.test.tsx src/pages/subscriber/LicenseDetailPage.test.tsx --maxWorkers=2 --reporter=dot passed 61/61 in two files. Repeated on final edits.
3. With the default local timezone, node_modules/.bin/vitest.cmd run SalesMemberNotice LicenseDetailPage LicenseListPage DownloadHistoryPage PricingConsentPanel ProfilePage SubscriptionManagePage salesCandidate --maxWorkers=2 --reporter=dot passed 222/222 in ten files. Counts overlap.
4. Local eslint.cmd and prettier.cmd --check passed on ProfilePage.tsx, ProfilePage.test.tsx, LicenseDetailPage.tsx, LicenseDetailPage.test.tsx and SalesMemberNotice.tsx. git diff --check reported no tracked whitespace failures on those paths.

## Risks / Rollback

Only synthetic, local rendering and source comparisons. Owner mismatch tests use simulated inconsistent responses. No actual account leak observed. No operational access, backup run, message, payment, external registration or deployment. Revert only the named candidate hunks and their tests to unwind. Preserve preexisting worktree edits, B2 gating and settlement records.

## Addendum on authenticated Blob responses

The MA's wider local run reported one failure in 771 tests at TrialSessionBoundary.test.tsx:401. The test expected a simulated HTTP 403 from the original download route, now blocked by client.ts before dispatch. The MA assigned the adjacent regression check under this WI. No application code changed for this finding.

In frontend/src/router/TrialSessionBoundary.test.tsx around line 390, assert that the held original request never calls the adapter and preserves the user and consent state. Independently request an authenticated /licenses/me read with responseType blob through an in-memory adapter. Assert the authenticated dispatch, Blob 403, consent gate and session clearance after TRIAL_CLOSED. No actual server response was used.

From frontend, node_modules/.bin/vitest.cmd run src/router/TrialSessionBoundary.test.tsx --maxWorkers=2 --reporter=dot passed 24/24 at 00:13 KST on 2026-12-20. Local ESLint, Prettier --check and git diff --check passed for that test file. The MA owns the wider rerun. Reverting this test hunk would reinstate the obsolete setup.
