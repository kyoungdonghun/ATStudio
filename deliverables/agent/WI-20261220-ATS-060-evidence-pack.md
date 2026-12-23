# Evidence Pack WI-20261220-ATS-060

## Summary

Windows local synthetic acceptance on 2026-12-20 KST. qa-integ, main 2076274 plus working files, [approved scope](../user/REQ-20261220-ATS-019.md). No production access, scheduler changes, outbound provider calls or repository publishing.

## Scope / DoD Check

- Isolated MySQL and Java 17 local JAR. Capture a single signup verification through loopback SMTP and use a strict HTTP stand-in for billing key issue and monthly charge.
- Compare order, entitlement, success outbox, first and repeat WAV hashes, quota, license ownership and other actors.
- Provide a temporary loopback browser relay for the standalone page only. It restricts host, origin and write marker, suppresses request logging and verifies app response identity.

## Reference Documents

Tier 0 standards, Tier 1 quality and security policies, and Tier 2 context are listed in the [handoff](WI-20261220-ATS-060-handoff.md). [Previous review](WI-20261220-ATS-057-evidence-pack.md).

## Evidence Pointers

- [Python replay and provider stand-ins](../../scripts/validation/sales_journey.py)
- [Browser relay](../../scripts/validation/sales_journey_relay.py) and [relay checks](../../scripts/validation/test_sales_journey_relay.py)
- Build from WI-058 and WI-059 using ats-local-14-20261220. Observed JAR SHA-256 949e426a5272a272dce7cbee06a9fbd0502e5c133cd614512ec969b9787bf779.

## Commands & Outputs

Run from the repository root with Python 3.14, assertions enabled, local MySQL binaries and FFmpeg as for the migration fixture.

- python -B scripts/validation/test_sales_journey_relay.py passed 3 checks covering the entry, unapproved paths and hosts, stale writes, origins and mismatched app responses.
- python -B scripts/validation/sales_journey.py passed on the first synthetic positive replay. Registration 201, local verification 200, login 200, original blocked 403, preparation 201 and consent 200. Two confirmations returned 200 with one mock issue and one mock charge. ACTIVE plus one PAYMENT_SUCCEEDED outbox entry, two WAV responses with the expected fixture digest and one UUID and order period. One daily slot used with four left. Other member received 404 on license detail and empty list. Both that member and admin received 403 on the synthetic original.

- Final HTTP rerun with negative cases on the same JAR passed. Four of five confirmations and missing renewal consent returned 400 separately. Confirming before consent returned 400. No issue or charge call and no consent, sales entitlement, user subscription or license row existed then. Completing valid consent and both confirmations on that same order passed all positive and cross-role checks again.

## Browser replay pattern

Run separately from the HTTP replay. Add scripts/validation to Python's import path and import journey from sales_journey and relay from sales_journey_relay. For an ephemeral local Playwright browser context with only the loopback origin permitted, use this sequence. Do not log inputs, enable tracing, use a real account or persist browser storage.

~~~python
with journey() as (fx, lab), relay(lab):
    page.goto("http://127.0.0.1:18084/")
    for stage, label in enumerate(["가입 신청", "메일 인증", "로그인", "월간 주문 준비", "동의 저장",
                                   "모의 승인", "시험 음원 받기", "다시 받기", "로그아웃"]):
        button = page.get_by_role("button", name=label, exact=True)
        button.wait_for()
        if stage in (0, 2):
            page.fill('input[name="password"]', fx["LOGIN"])
        elif stage == 1:
            page.fill('input[name="token"]', lab.token())
        for box in page.get_by_role("checkbox").all():
            box.check()
        button.click()
    page.get_by_text("로그아웃 완료", exact=True).wait_for()
    assert lab.mails == lab.issues == lab.charges == 1
~~~

This is an equivalent example for the MA browser replay, not another independently executed test.

## Risks / Rollback

The fixed test origin and generated synthetic state are short lived. Context exit stops the owned app, local responders and isolated MySQL. The relay is not nginx. Signup uses local SMTP and the payment message is queued only. No Toss TEST, LIVE or SENS service delivery was exercised here. No operational rollout.
