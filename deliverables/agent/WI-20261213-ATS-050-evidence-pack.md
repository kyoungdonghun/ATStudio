# Evidence Pack for WI-20261213-ATS-050

2026-12-13 KST · QA Integration · [Handoff](WI-20261213-ATS-050-handoff.md) · [REQ](../user/REQ-20261213-ATS-006.md) · [Summary](../user/WI-20261213-ATS-050-summary.md)

## Summary and DoD

- [x] Reflect MA's roster finding and amended instructions about unreachable pilot addresses. Rebuild a new review bundle. Preserve all prior bundles.
- [x] Check WI044 application bytecode, WI045 assets, current review text, agreement pins, real browser navigation, signup, reconsent, company rejoin and stored choices together.
- [x] Confirm offline provider boundaries and stop both owned listeners.
- [ ] The harness used a disposable local Spring fixture and compiled assets. Native service launch, VPS routing, genuine devices, live addresses, SMTP delivery, provider transactions, existing member accounts, and the actual closure notice remain outside this test.

## Reference documents

Injected from WI050 under `.claude/config/context-injection-rules.json` for QA Integration.

| Tier | Inputs |
|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md |
| 1 | docs/policies/{security-policy,quality-gates,access-control-policy}.md |
| 2 | AGENTS.md, docs/index.md, .agents/skills/react-best-practices/AGENTS.md, docs/adr/ADR-20261212-001-b2-trial-membership.md, docs/ui, docs/design, src/main, frontend/src, scripts/validation |
| 2 | REQ-20261213-ATS-{003,004,005,006}, WI-20261213-ATS-{029,032,033,038,039,043,044,045} and the new MA decision within WI050 |

## Evidence pointers

- `scripts/deployment/b2_policy/prepare.py` and `test_prepare.py` contain only a narrow closure wording and assertion change. MA reported 30 pilot accounts with non-receiving addresses. All users get advance notice on the site. Only members with a reachable address get additional email. No recipient substitution. No delivery operation or roster access by QA.
- The current private review root is `build/WI-20261213-ATS-043/review-tpq5iea0/`. Old WI043 outputs remain intact. The date 2026-12-13 is a local mock input. Reissue and revalidate every pin with the actual date before publication. The revised 01, 02, 03 and unchanged 04 lengths are 20,378 / 9,637 / 1,215 / 654 characters and 47,850 / 22,192 / 2,829 / 1,480 UTF-8 bytes respectively. No approved release digest was created. Earlier WI043 operator and retention limitations still apply.
- Ignored `build/WI-20261213-ATS-050/run.py`, SHA-256 `6d8c651c1497ce5dcf8406ad2b694d27d9985cf3e892b91121d222c182789336`, reuses the verified WI039 and WI029 harnesses. The original harness files, application artifacts and earlier receipts remain unchanged. Only fresh per-run copies are instrumented.
- Exact WI044 JAR SHA-256 `39825b9c50787f6874ab4a4e826f9c499e97d6f290b194d1cb2d133d036bb876`. Compared all 751 compiled classes and B2 marker to its class entries before running browser actions. The actual server process was a Spring test host. Exact sorted WI045 frontend manifest digest `1d3bddfcd688872504ca4dc0bb492b9624d1043922940c604b6c969e3f387494` over 152 files. The local preview pointed at those exact assets.
- The new driver reproduced the private inputs and checked the selected bytes before launch. Dynamic Spring properties and the preview read the selected private files in memory. Only role labels, version pins, non-sensitive switches and input paths went into the fixture environment. Real operator content did not enter environment values or command arguments. Screenshots tested layout in memory. Browser failure output is limited to stage, exception class and code positions.

## Commands and results

```powershell
python -I -B -S scripts/deployment/b2_policy/test_bind.py
python -I -B -S scripts/deployment/b2_policy/test_prepare.py
python -I -B -S scripts/deployment/b2_policy/prepare.py --effective 2026-12-13
python -X utf8 -I -B -S build/WI-20261213-ATS-050/run.py
```

The generator creates a fresh private directory each time. The pinned harness reads the exact existing review directory recorded above. The original private local inputs and WI029 dependencies are required. Do not rebuild historic bundles in place.

- All 9 binding and 10 preparation checks passed. Integration run `local-4barg2lq/b2-20261213112838` exited 0. Aggregate receipts are under its nested `build/WI-20261212-ATS-014/b2-20261213112838/`. Gradle was offline with test-only H2 in MySQL compatibility mode, mocked SMTP/NCP and in-process billing. External browser requests were denied. The provider SDK route fulfilled a local test double. Only the expected CDN host was refused on each device.
- Desktop monthly and emulated mobile annual each observed 138 API responses with zero server 5xx. All 18 new-tab document visits across home, signup and reconsent matched the exact legal text and expected business anchor. The tabs used opener isolation, no active external resources and no horizontal overflow. A fixture-only static middleware served the exact two files. This does not itself verify Nginx.
- Actual Korean terms and choices matched capability text, displayed details, POST versions and database versions. Under-age declaration omission blocked submission. Marketing refusal and selection were exercised separately. Stale-version members were forced through the updated documents and resubmitted the expected mandatory pins with marketing off. Subsequent records confirmed reconsent. Both users withdrew, then rejoined as company members with the same synthetic emails. No company telephone control or value appeared. A null wire field is allowed. Company name and null company telephone were confirmed in both new DB rows.
- Lifecycle receipt confirmed two prior identities, two erased accounts, two fresh identities, two mock key revocations and intact catalog. The test catalog contained 210 active tracks and 40 tags. Payment receipt confirmed two mock charges and zero additional charges. Mock mail totals were four verification, two payment and two cancellation, zero external delivery.
- The two listeners on loopback 19412 and 19413 closed. Checked 25 run text, receipt, markup, configuration and log files against the actual private email, owner, address and registration literals with zero matches. No screenshot files were persisted. This is a targeted scan of identified output types.

## Risks and rollback

WI047 should independently verify the latest pins, native static routes and service configuration. Keep all generated private content out of Git and public delivery until separate signoff. No original customer account was touched, no real notice sent and no actual TEST bill requested. The review revision remains private. Withhold the bundle to roll back. Reverting to earlier wording would omit the pilot address exception.
