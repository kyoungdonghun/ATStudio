# Evidence Pack WI-20261220-ATS-142

## Summary and scope

Original ⑮, se, 2026-12-20 KST. Windows main 207627434fa350a8908f9d4eb02d1115a9ce9496 plus working tree. [WI130](WI-20261220-ATS-130-evidence-pack.md), [WI131](WI-20261220-ATS-131-evidence-pack.md) and [WI140](WI-20261220-ATS-140-evidence-pack.md). Local protocol verified. External use remains on hold.

## Evidence

- [pc_mail.py](../../scripts/validation/sales_pc/pc_mail.py#L42) uses the reviewed [restricted relay](../../deploy/single-vps/restricted-mail/relay.py#L267) on 127.0.0.1:19125 with atstudio-app and a random per-run password. Accept one exact original signup template and the WI130 TEST receipt in sequence. Match the designated address, member 3, event fingerprint, monthly KRW 9,900, paid order, consent, charge, period and already committed CLAIMED notice. Exclusive, flushed marker files survive uncertain outcomes. Never repeat a claim.
- [Operator branch](../../scripts/validation/sales_pc/pc_mail.py#L240) needs an interactive operator, today's December 2026 KST count at most 998, confirmed two free deliveries with zero incremental cost, exact existing recipient and service pins, protected mail-only Windows reference, reviewed JAR hash and private state. Recheck before submission. Reuses SensTrialSubmit and SalesMailSubmit from scripts/validation/feature-trial with framed stdin. No configuration or secrets in command arguments. Use the fixed Windows PowerShell path because the conventional PowerShell 7 install was absent locally.
- [Offline branch](../../scripts/validation/sales_pc/pc_mail.py#L159) imports the legacy protocol with empty routing configuration and never selects a provider worker.

## Tests

- python -B -m unittest scripts.validation.sales_pc.test_pc_mail passed seven [cases](../../scripts/validation/sales_pc/test_pc_mail.py), including reset, wrong templates and address, mismatched amount and period, missing order, unknown verification and receipt, duplicate and month rollover.
- Independently compiled both Java submitters with prepare() and the PC JAR SHA-256 5a306057f4a2daab94e9903e83d27edabddc56c5cf11f4a52c5e828132bbeba2. Used the two MailTest.message variants and parse_message, synthetic three-field credentials and isolated empty LOCALAPPDATA. PropertiesLauncher dry 1 for SensTrialSubmit and dry 10 for SalesMailSubmit both exited zero. WI141 owner separately reported browser and local MySQL integration with one verification and one receipt using this offline relay.

## Risks / rollback

No protected sender, routing pins, usage, price, actual SENS delivery or recipient inbox inspected. Count and free allowance depend on current operator evidence. Do not invoke operator_mail unless the user resumes and confirms. Stop the private runner and keep markers on uncertainty. WI143 owns launch and cleanup, WI139 review. No deployment or ⑱ activity.

## Reference documents

[Handoff](WI-20261220-ATS-142-handoff.md) and [REQ-031](../user/REQ-20261220-ATS-031.md). MA injection per .claude/config/context-injection-rules.json, se implementation. Tier 0 docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md. Tier 1 docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md. Tier 2 docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md.
