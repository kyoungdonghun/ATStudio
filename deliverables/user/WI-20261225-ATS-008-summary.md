# WI-20261225-ATS-008 · Stage ⑮ PC trial

**The launcher passed local tests. External requests remain blocked.** On December 25, 2026 KST, the Windows PC rehearsal used the corrected JAR beginning `54bb69d5` with a synthetic participant, an isolated database and the offline NHN worker. Chrome completed one simulated monthly STANDARD purchase for KRW 9,900. The accepted verification and receipt matched the same participant and order. A second, standalone startup check created no orders, agreements, tokens or messages.

The [launcher](../../scripts/nhn_mail/pc_launcher.py) keeps the historical SENS operator and existing offline JAR unchanged. It refuses external entry before reading any private input. The [local guide](../../scripts/nhn_mail/PC-LAUNCHER.md) explains how to inspect and reproduce the candidate.

**Before the first external TEST**, independently review the exact code and artifacts and implement the protected enrollment reader. Verify NHN billing registration, authorized sender, usage, two reserved free messages, zero additional cost, the designated TEST merchant and adult recipient. Obtain explicit authorization for one issuance, one approval and two messages. Preserve any uncertain result without retry. No provider acceptance, inbox delivery or payment was tested externally.

[Evidence and test boundaries](../agent/WI-20261225-ATS-008-evidence-pack.md) · [Approved scope](REQ-20261225-ATS-002.md)
