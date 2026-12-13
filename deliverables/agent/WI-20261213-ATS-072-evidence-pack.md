# WI-20261213-ATS-072 · Cutover integration review

[Handoff](WI-20261213-ATS-072-handoff.md) · [REQ006](../user/REQ-20261213-ATS-006.md) · [Summary](../user/WI-20261213-ATS-072-summary.md)

## Scope and disposition

2026-12-13 KST. Independent Windows qa-integ review of the working tree on main 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81. [WI068](WI-20261213-ATS-068-evidence-pack.md) covers the previously tested database, service and witness adapters. File hashes for field_service, cutover, point_link and point_link_pc agreed with [WI069](WI-20261213-ATS-069-evidence-pack.md), [WI070](WI-20261213-ATS-070-evidence-pack.md) and [WI071](WI-20261213-ATS-071-evidence-pack.md).

- [x] Matched the six roots, public media and private marker, ledger header and history prefix, 12 billion byte ceiling, release and helper pins, original DDL and five migration hashes, schema commitment, db_digest and seal fields and replay callback arguments. Compared the source call keyword list in cutover._perform against the signature inside point_link.publisher.
- [x] Confirmed that the replay callback requires distinct restored files, original media comparison, latest proof, one replay, and shutdown of the replay and intermediate databases before accepting the witness. Activation consumes the verified result only after the bound-phase checks. Post-enrollment ambiguity blocks the previous writer.
- [x] Independently confirmed the release archive's JAR SHA-256, sorted frontend file digest and JAR-internal schema.sql digest match build/WI-20261213-ATS-046/b2-daily.zip's b2_observe.py constants. The older source template receives its new values through release_046.backup(). This is an artifact check only. The daily service's effective paths, new DB and scheduling still need commissioning.

## Reproduction

From scripts/deployment/b2_cutover_host run these focused Windows commands. The reviewer used the same unittest classes in one isolated interpreter with that directory plus b2_data_transition, b2_initial_db and its operator directory added to sys.path. Eight passed in 2.197 seconds.

~~~powershell
python -I -S -B point_link_test.py Tests.test_permissions Tests.test_frames Tests.test_media
python -I -S -B test_cutover.py Workflow.test_order Workflow.test_pre_claim Workflow.test_post_claim Workflow.test_replay_failure Workflow.test_start_failure
~~~

The WI071 owner log build/WI-20261213-ATS-071/paired.log separately recorded a 19-frame paired trial, ten synthetic objects and a 172-byte seal with simulated storage. The MA reported successful read-only host checks of 423 files, local mail greeting, app, proxy and lock. This reviewer accessed no live system, private material or external service. The integrated production connection has not been established by the tests.

## Risks and rollback

Keep the supervisor's own authority callback cheap, independent and valid across staging, fencing and startup. Require private umask, no new privileges, zero core limit, protected module paths, time-bounded binary streams separate from progress and a verified peer. WI071 temporarily imports vetted Debian packages in the isolated no-site supervisor and removes the path around replay. It does not provide process separation. Validate this exact import path on Linux before stopping services. Preserve the pending receipt and authority claims. Never reissue an uncertain PUT or enrollment. Only positively established untouched pre-claim failures qualify for B1 recovery. Any post-claim failure requires reconciliation with the authoritative ledger and PC state. A PC OPEN record alone cannot establish service health. Check ordered probes and the final service marker independently if transport ends.

## References

Injected qa-integ context per .claude/config/context-injection-rules.json. Tier 0 core principles, documentation and development standards, glossary. Tier 1 security, quality and access policies. Tier 2 AGENTS, docs/index, React guidance, ADR-20261212-001, REQ003–006, WI029, WI032–033, WI038, WI068–071. Reviewer writes limited to the linked summary, this pack and REQ status.
