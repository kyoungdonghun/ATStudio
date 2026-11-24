# Local backend sales candidate packaging gate

WI-20261124-ATS-009 · 2026-11-24 KST · SA · [handoff](WI-20261124-ATS-009-handoff.md) · [approved scope](../user/REQ-20261124-ATS-004.md).

The [Gradle entry point](../../build.gradle) orders local candidate settings checks before bootJar. [Candidate admission](../../scripts/deployment/check_sales_candidate.py) requires explicit bound signup consent, then reuses the WI008 Toss checker and the existing read-only bundle validator. Projected settings are supplied on bounded stdin. The task emits fixed result codes. Historical hash-pinned bootstrap, schema and pilot release scripts remain untouched. No external providers, real secrets, server or DB were used.

- `python -B -m unittest discover -s scripts/deployment -p test_sales_candidate.py` passed 4 cases. Coverage includes off, synthetic test/live, rejected mismatched settings, failed template audit, malformed/oversized input and sanitized results.
- `python -B -m unittest discover -s scripts/deployment -p test_toss_sales_preflight.py` passed 6 existing cases.
- From the root, piped synthetic `APP_CONSENT_POLICY_BIND_AT_SIGNUP=true` to `gradlew.bat --offline --no-configuration-cache --console=plain -I build/WI-20261124-ATS-009/isolated.gradle prepareSalesCandidate`. Gate PASS; bootJar succeeded; default Toss mode off. Repeating with false returned a failing exit, SIGNUP_CONSENT_BINDING_REQUIRED, and no bootJar execution. Separate build directory prevents replacing previous release artifacts. See [usage and scope](../../scripts/deployment/README.md#b2-local-sales-candidate-preparation).

The local result attests to the provided projection and public candidate templates. Source compilation overlapped other local work, so this is not a release identity or an approved integrated final binary. Existing target runtime, encryption-key configuration, real policy inputs, provider billing contracts and costs require their own evidence. Rollback of this local work removes the two tasks, wrapper/tests and new usage section only. WI011 consumes the local contract.
