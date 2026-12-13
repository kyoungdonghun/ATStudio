# WI-20261213-ATS-041 · Local TEST integration baseline

2026-12-13 KST · qa-integ · Windows, main 0d2299e with existing worktree changes. [Handoff](WI-20261213-ATS-041-handoff.md) · [REQ006](../user/REQ-20261213-ATS-006.md) · [Summary](../user/WI-20261213-ATS-041-summary.md)

## Scope and DoD

- [x] Reproduce a WI029 transport archive and compare against actual WI033 backup code. Preserve original bytes and field pins.
- [x] Prepare B2 TEST arguments, protected input checks, authenticated mail delivery components and two extra static policy routes.
- [x] Verify fail-closed examples locally. Report unproven field conditions to MA. No deployment, remote access, private input, mail submission, payment or change to existing artifacts.

The WI029 application archive is a comparison baseline only. The changed account UI and mail guard need a new reviewed web release and consistent backup pins.

## Injected references

Tier 0 core principles, development standards, documentation standards and glossary under docs/standards. Tier 1 security, quality and access-control policies. Tier 2 AGENTS, .claude/config/context-injection-rules.json, docs/index.md, React guidance, ADR-20261212-001, REQ003–006, WI012, WI029, WI032–033 and WI038 per handoff. Compared deploy/single-vps, scripts/deployment/b2_nginx.py, backup/b2_native and scripts/validation/vps-selling-web. The local QEMU method follows WI020 and WI035.

## Evidence and reproduction

[Source directory](../../scripts/deployment/b2_release_check/) · [Local artifacts](../../build/WI-20261213-ATS-041/). From the root on Windows Python 3.14.3 and javac 17.0.12, run without --check first to assemble missing outputs exclusively.

~~~powershell
python -I -S -B scripts/deployment/b2_release_check/assemble.py --check
python -I -S -B scripts/deployment/b2_release_check/public_routes.py --check
python -I -S -B scripts/deployment/b2_release_check/test_release.py
python -I -S -B -m unittest discover -s scripts/deployment -p 'test_b2_nginx.py'
~~~

| Output | Bytes | SHA-256 |
|---|---:|---|
| release.zip | 71891185 | 89cf7b901e7114d9a88374f67826b65b0f73b93dbfcb7eb225fa9cffe50783cb |
| mail.zip | 36810 | 8d8cd0cfebe98168e744c0642b0392bdfcf6b3ea035316952d87fb2416437f13 |
| render_v2.py | 19513 | 5d79f70959ee426f14af63af2496af13a720d46938031da957a06e53326fec18 |
| render_with_policy_v2.py | 20757 | 9b305894340397fb970aaa9dbfc5be118a0807b6a8a1b5ba222d20ddb5a5464a |

Both archive byte checks passed. The JAR marker, schema digest and all 152 assets match WI033. The Java sender classes agree with the prior operational manifest. A separate regular copy of the reviewed release JAR is required for the sender. SalesMailSubmit dry template 17 passed and an altered body was refused, without loading provider pins. The first standalone render.py and render_with_policy.py omitted the media limits template. Both are withdrawn. The v2 generation keeps that template and the checks of the three target files. Synthetic comparisons passed 6 integration and 8 original route tests. The two exact GET/HEAD locations under /trial serve only privacy.html and terms.html from the sibling release 20261212-b2-test-policy/public-policy with no-store and security headers. Removing those blocks reproduces the original output byte for byte. Validate actual document digests and nginx -t on target before any reload.

### Mail sandbox

The existing sender denies /etc/atstudio, including the service hash reference. The [pin-only mount](../../scripts/deployment/b2_release_check/mail-vault.conf) overlays that path with a dedicated root-owned 0555 directory /etc/atstudio-restricted-mail/routing-view containing only routing-pins/service.sha256 (0555 parent, 0444 file), below a 0700 private parent. Verify identity, exact inventory, regular files, no links, and unchanged stock unit with no unknown overrides before use. Preserve the other three denied paths. The independent approval digest stays outside the repository.

[Receipt](../../build/WI-20261213-ATS-041/01/result.json) SHA-256 a923f91c22d46834bea3bd7396533ebe77947b4de368dd3ed08effbdc8f6455b. Reproduction uses python -I -B build/WI-20261213-ATS-041/check.py 01 with an unused two-digit attempt number. An isolated Ubuntu Noble snapshot with no NIC, masked SSH, no SSH host keys, one vCPU and 1536 MiB ran 150.2s and powered down. All three systemd definitions passed verification. A synthetic DynamicUser probe reproduced the invisible pin, then a missing source refused startup (226/NAMESPACE, expected failure), and a prepared source exposed only the read-only pin, retaining all unrelated blocks. The underlying synthetic files were unchanged. Input hashes rechecked, zero residual temporary files. This tested the unit sandbox with a probe in place of the relay, no real service credentials.

## Risks, field handoff and rollback

- runtime.py assembles only the reviewed overrides. Use a fresh process with separately validated DB, JWT, JVM and system settings. Supply independent approved pins, the exact WI039 policy manifest and TEST billing pair, no ambient provider credentials, alternate endpoints, inherited B1 CLI overrides or test bootstrap. Confirm absolute JAR, bridge, continuity binding and protected trial-ledger file. Preserve its append authority and only allow writing the exact file under the existing service sandbox.
- Check that no active jobs, outbound queues or duplicate writer can run before switching. Prepare the sender with preserved SMTP hop, encrypted provider credential and ledgers, separate pinned class files and JAR, operational drop-in, read-only policy and artifact credentials. Reconcile all sources of monthly usage, claims and approved caps before dispatch. The WI029 baseline suppresses campaign dispatch. A new release requires separate advertising guards for policy-only notices.
- Hold the cutover on any missing approval, key, data protection, writer, package, route or quota condition. Keep the B1 restore point. Before reopening writers, use the reviewed data rollback path and prior units, site and sender together. Preserve all receipts, exclusions and uncertain operations. Never replay mail or billing to recover an unknown outcome. Local rollback consists of withholding the candidates. WI042 reviews the revised bundle and field evidence.
