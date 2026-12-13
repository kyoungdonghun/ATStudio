# WI-20261213-ATS-046 · B2 TEST candidate

2026-12-13 KST · qa-integ · Windows main 0d2299e plus existing worktree. [Handoff](WI-20261213-ATS-046-handoff.md) · [REQ006](../user/REQ-20261213-ATS-006.md) · [Summary](../user/WI-20261213-ATS-046-summary.md)

## Scope and DoD

- [x] Compare WI044 and WI045 against WI041. Prepare separate application, sender, inventory, runtime overlay, route renderer, unarmed backup, witness and host probe.
- [x] Rebuild and compare every output. Check drift rejection, cap enforcement, advertising and reserved-domain refusal, authenticated loopback and native dry templates.
- [x] Exercise the revised backup with isolated synthetic data. Preserve original sources, pins, products and evidence.

Tier 0 core principles, documentation and development standards and glossary. Tier 1 security, quality and access policies. Tier 2 AGENTS, context injection, current decision entry, React guidance, ADR-20261212-001, REQ003–006, WI029, WI032–033, WI038, WI041–045 per handoff. Changes limited to four new local sources, own ignored artifacts and this WI evidence pair.

## Reproduction

Use Python 3.14 and JDK 17 on Windows. From the repository root with the approved inputs present, omit --check once for exclusive creation. The [builder](../../scripts/deployment/b2_release_check/release_046.py) SHA-256 is a5f2ad3a85c51f3adf344cfd3e1705680976e46f4786153a1a437fc27bbd5e75. [Products](../../build/WI-20261213-ATS-046/) remain local.

~~~powershell
python -I -B -S scripts/deployment/b2_release_check/release_046.py --check
python -I -B -S scripts/deployment/b2_release_check/test_worker_046.py
python -I -B -S scripts/deployment/b2_release_check/test_mail_046.py
~~~

| Output | Bytes | SHA-256 |
|---|---:|---|
| release.zip | 71892287 | 648bf06c3772ddadad7354595b8591d28dfee39c847bacebe43cd33dca0b70a0 |
| mail.zip | 37597 | d89b841b6dd8d5af96f17b3636835ad2c11007f8942702a5108107399aed77f3 |
| render_with_policy_v2.py | 20757 | 9b305894340397fb970aaa9dbfc5be118a0807b6a8a1b5ba222d20ddb5a5464a |
| SHA256SUMS | 16913 | a928560ea5e4c7d11dce0c8011b45011f6995ed8b434e29c05887e97cdfa686e |
| runtime.py | 8030 | dd987f3f4acbe15b6dc8e2dd0d292a86a7789fb395cee6f63852f4a7d7fe50e0 |
| policy_046.py | 1809 | 7f426ffe94578bda9c28c5037c1feb08adbefff692b3790271701a2cdbf7f562 |
| b2-daily.zip | 387216 | 7778122bfbbadc9f9953737a5bdb029f7d9fe4c78427f0463c34fb62c7f4acf6 |
| b2-witness.zip | 28853 | 8a2cb23d20d8a37ce92d0aabc6d86f9a7bfd55f5e49e00af89d2406efac3b1cb |
| evening_host_check.py | 10280 | 53cd49856a40f5cced451caef1b228d307f26cb5c2f9233f1af9fe2712448739 |

## Findings

- All nine rebuilt outputs matched. JAR 39825b9c50787f6874ab4a4e826f9c499e97d6f290b194d1cb2d133d036bb876 differs in UserService and six campaign classes only. UI inventory SHA-256 1d3bddfcd688872504ca4dc0bb492b9624d1043922940c604b6c969e3f387494 covers 152 assets. Eighty-eight changed by path or content, including build hashes. Entry roles match after normalizing chunk suffixes. The WI041 renderer is unchanged. Public policy documents remain separate.
- [Worker](../../scripts/deployment/b2_release_check/test_worker_046.py) passed four tests in 50.852 s, including 42 internal checks in 49.075 s. The original archive reproduces before pin substitutions. Only the observer's JAR and UI pins and its custody digest changed. Verified all 22 entries, updated host archive check, unchanged witness, time boundaries, and prior, missing and drifted archive refusals. Child audit hooks blocked process and socket creation during the synthetic workload. Temporary inputs were retired.
- [Sender](../../scripts/deployment/b2_release_check/test_mail_046.py) passed eight tests in 25.621 s. Java dry accepted 17 synthetic messages across account kinds 1 and 3 and kinds 10–24. Operator notices 17, 21 and 22 refused wrong recipients. Kind 25 failed both in Java and before the relay worker. The ephemeral loopback SMTP test saw unauthenticated 530, reserved .invalid recipient 550, advertising 451 and privacy notice 250 with a fake submission sink. Case and terminal dots were tested. Rejections before the worker left zero claim rows. The listener closed.
- A separate [policy](../../scripts/deployment/b2_release_check/policy_046.py) binds the reviewed runtime and artifact approvals to the B2 TEST overlay. The application allowance is 500 reservations per KST calendar month and 15 per case-normalized address per KST day across kinds. Unknown attempts count. Tested the 500th and 15th approvals and first excess, duplicate suppression and the five-second same-address same-kind interval. Cap, pin and activation drift failed closed. This is an application budget independent of usage by other senders or provider free-tier availability.

## Field handoff and rollback

WI047 must compare these exact bytes with the final host setup and separately bound terms, notice and consent documents. Supply independent approvals for the sender, policy, contact and protected TEST inputs. Dispatch of non-advertising campaigns is enabled only in the new binding. Check existing audiences, reserved addresses and outstanding claims before enabling writers. Use the reviewed WI041 pin-only mount and operational drop-in with serve-sales, retained ledgers, separate regular copy of the exact new JAR, matching classes and sales-artifacts credential. Preserve existing independent admin alerts. Do not start a second sender or reset quota history. The reserved addresses cannot receive notices.

No credential, external message, live host, payment, production data, scheduler, nginx reload or actual recovery operation was used. Hold on drift, lack of approved inputs, unresolved dispatch or unsafe runtime. Local rollback withholds the products. For a later authorized switch, follow the reviewed B1 fallback, preserve exclusions and claims, and reconcile unknown operations before any retry.
