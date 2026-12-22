---
version: 1.0
last_updated: 2026-12-22
project: ATS
owner: qa-integ
category: evidence-pack
status: complete
---

# Evidence Pack for WI-20261222-ATS-010

## Summary

Independent local review of the NHN Java worker and Python launcher under [REQ-004](../user/REQ-20261222-ATS-004.md). The Windows checkout on main at 207627434fa350a8908f9d4eb02d1115a9ce9496 included uncommitted work. The reviewed candidate is identified by the hashes below. Verification date was 2026-12-22 KST.

## Scope and DoD

- [x] Checked the Stage C bridge and its callers against the [approved design](../user/WI-20261222-ATS-003-summary.md), public API excerpts supplied by MA and local JDK 17.0.12 sources.
- [x] Reproduced discrepancies using synthetic inputs. Reported findings to MA and coordinated the new build with the VPS and PC owners.
- [x] Built into two new directories, compared all four JARs, and tested with fake exchanges. No listener, network, private configuration, real account, payment, service, scheduled task or Git mutation.

## Reference documents

The [handoff](WI-20261222-ATS-010-handoff.md) provided the following context for qa-integ review under .claude/config/context-injection-rules.json.

| Tier | References | Use |
|---|---|---|
| 0 | docs/standards/core-principles.md, development-standards.md, documentation-standards.md, glossary.md | STD-001, STD-002, STD-004 and STD-005 |
| 1 | docs/policies/security-policy.md, quality-gates.md, access-control-policy.md | Scope, confidentiality and regression evidence |
| 2 | docs/index.md, docs/templates/eval-report-template.md | Current decisions and findings |
| Prior work | [WI004](WI-20261222-ATS-004-evidence-pack.md), [WI005](WI-20261222-ATS-005-evidence-pack.md), [WI007](WI-20261222-ATS-007-evidence-pack.md) | Previous contracts and baseline |

MA supplied excerpts from the [NHN v2.1 API](https://docs.nhncloud.com/ko/Notification/Email/ko/api-guide/) and [error codes](https://docs.nhncloud.com/ko/Notification/Email/ko/error-code/). No external service was queried by this WI. The general and authentication payloads, one-recipient response, grouping query and lookup status fields were checked. An authoritative mapping for arbitrary nonzero per-recipient codes was unavailable.

## Evidence pointers

Paths below are relative to [scripts/nhn_mail](../../scripts/nhn_mail/README.md) unless stated otherwise.

| Baseline and risk | Correction | Regression |
|---|---|---|
| WI005 fake exchange classified recipient result 777 as REJECTED. The code did not prove definitive refusal. | NhnClient.java lines 133–176 and nhn_bridge.py line 104 preserve a valid ID under UNKNOWN. Only explicit header -2001/-2002 with no result data returns REJECTED. | OfflineTest.submissions and BridgeTests.test_result |
| WI005 accepted a 101-character target on the fake exchange. Error -2040 identifies the provider limit. | Policy.java lines 82–87 and nhn_bridge.py line 174 limit addresses to 100. Java enforces Gmail for B2 administrator, OPERATOR and TRIAL while PC retains its independent pin. | OfflineTest.preflight and BridgeTests.test_preflight/test_java |
| WI005 accepted a 64-bit sequence from a response but refused lookup input at 2^31. | Policy.java lines 96–99 validates the original nonnegative 64-bit range. NhnClient.lookup still requires a unique row and the original group, even with a request ID. | OfflineTest.lookups and BridgeTests.test_match_result |
| The earlier .invalid fixture returned ACCEPTED with a deliberately wrong frame pin. | Main.java lines 36–42 isolates synthetic identities from the real transport. test/OfflineBridge.java uses the actual launcher checks for every fixture, builds the HTTP request, verifies headers and length, and returns a fake response. | BridgeTests.test_launcher_pins |
| Local JDK src.zip, java.net.http/jdk/internal/net/http/MultiExchange.java lines 99, 387 and 458–548 enable a connection retry by default. No duplicate delivery was observed. | nhn_bridge.py lines 28 and 160, offline_bridge.py and NhnClient.request require disableRetryConnect=true and redirects.retrylimit=1. The worker keeps a fresh direct HTTP/1.1 client without redirects. | BridgeTests.test_main_command_only/test_retry_settings and OfflineTest.bodyLimit |

Routing comparison covered deploy/single-vps/restricted-mail/relay.py, deploy/single-vps/operator-mail/OperationalMailSubmit.java, scripts/deployment/b2_release_check/runtime.py, scripts/validation/sales_pc/pc_mail.py and scripts/deployment/b2_evening_live/pc_monitor.py. Only the common component and its tests changed in this WI.

## Commands and outputs

The first temporary baseline harness attempted to extend a final test class and failed to compile. Calling its package-visible static fixtures from a separate temporary class reproduced the three Java discrepancies against WI005. The original .invalid case used a synthetic PC bridge with a substituted NHN_FRAME_SHA256. The table above records the observed results. All regression inputs are in the retained test sources.

Windows PowerShell 7 with Java 17.0.12 and Python 3.14.3, from the repository root. The two build paths must be fresh. For an existing candidate follow the [README](../../scripts/nhn_mail/README.md).

```powershell
& ./scripts/nhn_mail/build.ps1 -OutDir build/WI-20261222-ATS-010/dist
& ./scripts/nhn_mail/build.ps1 -OutDir build/WI-20261222-ATS-010/rebuild
Get-ChildItem build/WI-20261222-ATS-010/*/*.jar | Get-FileHash
& ./scripts/nhn_mail/test.ps1
python -B -m unittest discover -s scripts/nhn_mail -p test_nhn_bridge.py -v
```

The two builds had identical SHA-256 digests for all four files. The Jackson dependency digests remain in nhn_bridge.py. The existing WI005 worker still hashed to 760ED5906BBFCCF8BB73ACB75224B8FDBB57A2ED122212D6298DC835E03E0561.

| Candidate file | SHA-256 |
|---|---|
| nhn-mail.jar | 6EEBDC7F39654F18C85F2B50976F781AB45E07062C56B7899BD40C71621E1BEB |
| Main.java | C434C9DC0EEBBEF69E216CC879587643B28BF6BD58ECAE84305E10D5FD360BCE |
| NhnClient.java | 2A116BCCC182E1DE7C0ED631EBA9E54F8CF60432EB4FA1D06024E6716F06D862 |
| Policy.java | 0AE804E65B1717D632FC3E677436760ABBB42B87372A6B1E8F6E4384D6C104B4 |
| nhn_bridge.py | 29929CC6CC675F33E671D32D280A966206D1E9699344EB1D3F80E3297A224BF1 |

## Tests

Java passed 111 offline frames plus untrusted input, lost output, response body limits and child-process refusal. The subscriber accepted 262,144 bytes across chunks and cancelled at 262,145. Python passed nine launcher and process tests, including timeout, invalid output, tampered package, command settings and four route checks.

## Risks and rollback

These checks cannot establish live TLS, provider behavior, delivery, inbox placement, active SMTP timeouts or deployed configuration. Validate the actual SMTP wait against the 20-second worker budget and relay overhead before activation. Missing grouping keys and conflicting provider records remain held. No result permits automatic resubmission. Withhold this uninstalled candidate to roll back, retain all prior evidence and reconcile attempts before any separately authorized change.

Blocks none. The parallel route reviews use the same WI010 distribution.
