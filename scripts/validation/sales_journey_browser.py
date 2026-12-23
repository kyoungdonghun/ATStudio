"""Offline Chrome regression. Run each named case on a new disposable journey fixture."""
import argparse
import json
import os
from pathlib import Path
import secrets
import subprocess
from threading import Timer

from sales_journey import SHA, journey
from sales_journey_relay import relay

CASES = ('mail', 'lost', 'race')


def browser(lab, case):
    # No secrets in process arguments, environment, logs or persistent browser profiles.
    child = Path(__file__).with_suffix('.cjs').resolve()
    env = {k: os.environ[k] for k in ('SystemRoot', 'TEMP', 'TMP', 'PATH', 'USERPROFILE',
           'LOCALAPPDATA', 'APPDATA', 'ProgramFiles', 'ProgramFiles(x86)', 'PLAYWRIGHT_MODULE')
           if k in os.environ}
    with subprocess.Popen(['node', str(child)], cwd=child.parent, env=env, stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding='ascii') as proc:
        watchdog = Timer(150, proc.kill)
        watchdog.start()
        try:
            proc.stdin.write(json.dumps([case, 'At!'+secrets.token_hex(8)+'Z2!'])+'\n')
            proc.stdin.flush()
            if proc.stdout.readline().strip() != 'NEED_TOKEN':
                raise RuntimeError('Signup failed')
            proc.stdin.write(lab.token()+'\n')
            proc.stdin.flush()
            proc.stdin.close()
            result = proc.stdout.readline().strip()
            if result != 'OK' or proc.wait(10) != 0:
                if result in ('FAIL verify', 'FAIL login', 'FAIL order', 'FAIL confirm', 'FAIL delivery'):
                    raise RuntimeError(result)
                raise RuntimeError('Browser assertion failed')
        finally:
            watchdog.cancel()
            if proc.poll() is None:
                proc.kill()


def assertions(sql, lab, case, *, annual=False, cancelled=False, decisions=False, revision=False, retry=False):
    assert not revision or decisions
    assert not retry or (not decisions and not cancelled and case in ('annual-retry','monthly-retry'))
    status = 'CANCELLED' if cancelled else 'ACTIVE'
    if cancelled:
        assert annual and case == 'mail'
        assert sql("SELECT COUNT(*) FROM billing_agreements WHERE cancelled_at IS NOT NULL AND renewal_retry_at IS NULL") == '1'
    cycle, amount, interval = ('YEARLY', 99000, 'YEAR') if annual else ('MONTHLY', 9900, 'MONTH')
    assert lab.amount == amount
    assert sql("SELECT order_id FROM payment_orders") == lab.order
    assert lab.requests == 2 and lab.issues == lab.charges == lab.accepted == lab.mails == 1
    assert sql(f"""SELECT COUNT(*) FROM users u
        JOIN sales_order_quote q ON q.user_id=u.id AND q.amount={amount} AND q.billing_cycle='{cycle}'
          AND q.monthly_list_price=9900 AND q.next_amount=q.amount AND q.subscription_id=1
          AND q.plan_name='STANDARD' AND q.user_type='INDIVIDUAL'
        JOIN sales_order_consent c ON c.quote_id=q.quote_id AND c.confirmation_mask=31 AND c.renewal_accepted=1
        JOIN payment_orders o ON o.order_id=q.order_id AND o.user_id=u.id AND o.provider_attempt=1 AND o.status='DONE'
          AND o.amount=q.amount AND o.billing_cycle=q.billing_cycle
        JOIN sales_order_period d ON d.quote_id=q.quote_id
          AND d.ends_on=q.next_date AND d.ends_on=DATE_ADD(d.starts_on,INTERVAL 1 {interval})
        JOIN sales_payment_period r ON r.order_id=q.order_id AND r.user_id=q.user_id
          AND r.user_subscription_id=d.user_subscription_id AND r.subscription_id=q.subscription_id
          AND r.purpose='SUBSCRIBE' AND r.billing_cycle=q.billing_cycle AND r.currency=q.currency
          AND r.amount=q.amount AND r.monthly_list_price=q.monthly_list_price AND r.price_version=q.price_version
          AND r.starts_on=d.starts_on AND r.ends_on=d.ends_on AND r.approved_at IS NOT NULL
        JOIN sales_entitlement e ON e.order_id=o.order_id AND e.revoked=0
          AND e.cycle_start=d.starts_on AND e.valid_from=d.starts_on AND e.valid_until=d.ends_on
        JOIN user_subscriptions s ON s.id=e.user_subscription_id AND s.user_id=u.id AND s.status='{status}'
          AND s.id=d.user_subscription_id AND s.billing_cycle=q.billing_cycle AND s.subscription_id=q.subscription_id
          AND s.started_at=d.starts_on AND s.expires_at=d.ends_on
        JOIN billing_agreements b ON b.user_id=u.id AND b.status='{status}' AND b.next_billing_at=q.next_date
        JOIN subscription_payments p ON p.payment_order_id=o.id AND p.user_subscription_id=s.id
          AND p.payment_status='DONE' AND p.user_id=u.id AND p.amount=q.amount
          AND p.billing_cycle=q.billing_cycle AND p.subscription_id=q.subscription_id
        JOIN billing_mail_notices m ON m.user_id=u.id AND m.kind='PAYMENT_SUCCEEDED' AND m.status='PENDING'
        WHERE u.email='buyer@example.invalid' AND u.is_verified=1""") == '1'
    for table in ('sales_order_quote','sales_order_consent','payment_orders','sales_order_period',
                  'sales_payment_period','sales_entitlement',
                  'user_subscriptions','subscription_payments'):
        assert sql('SELECT COUNT(*) FROM '+table) == '1', table
    assert sql('SELECT COUNT(*) FROM billing_mail_notices') == ('4' if decisions else '3' if retry else '1')
    if retry:
        assert sql('SELECT COUNT(*) FROM subscription_price_changes') == '1'
        assert sql('SELECT COUNT(*) FROM subscription_price_decisions') == '2'
        assert sql("""SELECT GROUP_CONCAT(d.choice ORDER BY d.id) FROM subscription_price_decisions d
            JOIN users u ON u.id=d.owner_id AND u.email='buyer@example.invalid'
            JOIN subscription_price_changes c ON c.id=d.change_id
            JOIN user_subscriptions s ON s.user_id=u.id AND s.subscription_id=c.subscription_id
              AND s.billing_cycle=c.billing_cycle AND c.effective_on=s.expires_at
            JOIN billing_agreements b ON b.user_id=u.id AND b.next_billing_at=s.expires_at
              AND b.renewal_retry_at=DATE(UTC_TIMESTAMP()+INTERVAL 9 HOUR)
            JOIN billing_mail_notices m ON m.event_key=CONCAT('price-decision-',d.id)
              AND m.user_id=u.id AND m.kind='CHANGE_CONFIRMED' AND m.status='PENDING'
              AND LOCATE(FORMAT(c.new_amount,0),m.details)>0
            WHERE s.expires_at BETWEEN b.renewal_retry_at-INTERVAL 3 DAY AND b.renewal_retry_at-INTERVAL 1 DAY
              AND d.checkout_order IS NULL AND ((d.choice='ACCEPT' AND DATE(d.recorded_at)<s.expires_at)
                  OR (d.choice='WITHDRAW' AND DATE(d.recorded_at)=b.renewal_retry_at
                      AND LOCATE(CAST(c.effective_on AS CHAR),m.details)>0))""") == 'ACCEPT,WITHDRAW'
    if decisions:
        assert sql('SELECT COUNT(*) FROM subscription_price_decisions') == ('4' if revision else '3')
        assert sql('SELECT COUNT(*) FROM subscription_price_changes') == ('2' if revision else '1')
        first, second = (119000,139000) if annual else (11900,13900)
        previous, changed = (first,second) if revision else (amount,first)
        assert sql(f"""SELECT GROUP_CONCAT(d.choice ORDER BY d.id) FROM subscription_price_decisions d
            JOIN users u ON u.id=d.owner_id AND u.email='buyer@example.invalid'
            JOIN subscription_price_changes c ON c.id=d.change_id
            JOIN sales_payment_period p ON p.subscription_id=c.subscription_id AND p.user_id=u.id
              AND c.billing_cycle=p.billing_cycle AND c.previous_amount={previous} AND c.new_amount={changed}
            JOIN billing_mail_notices m ON m.event_key=CONCAT('price-decision-',d.id)
              AND m.user_id=u.id AND m.kind='CHANGE_CONFIRMED' AND m.status='PENDING'
              AND LOCATE(FORMAT(c.previous_amount,0),m.details)>0 AND LOCATE(FORMAT(c.new_amount,0),m.details)>0
              AND LOCATE(CAST(c.effective_on AS CHAR),m.details)>0
            WHERE c.effective_on=DATE(UTC_TIMESTAMP()+INTERVAL 9 HOUR)+INTERVAL 1 DAY
              AND d.checkout_order IS NULL""") == 'DECLINE,ACCEPT,WITHDRAW'
    delivered = case == 'mail'
    for table in ('payment_refunds','sales_refund_case','sales_entitlement_decision'):
        assert sql('SELECT COUNT(*) FROM '+table) == '0', table
    for table in ('licenses','sales_license_period','track_downloads'):
        assert sql('SELECT COUNT(*) FROM '+table) == str(int(delivered)), table
    if delivered:
        assert sql(f"""SELECT COUNT(*) FROM sales_license_period l
            JOIN licenses x ON x.id=l.license_id AND x.user_id=l.user_id AND x.license_code=l.license_code
            JOIN track_downloads t ON t.user_id=x.user_id AND t.track_id=x.track_id
            JOIN sales_order_quote q ON q.order_id=l.order_id AND q.user_id=l.user_id AND q.quote_id=l.quote_id
            JOIN sales_order_period d ON d.quote_id=l.quote_id AND d.starts_on=l.starts_on AND d.ends_on=l.ends_on
            WHERE l.track_id=1 AND x.track_id=1 AND l.audio_sha256='{SHA}'""") == '1'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cases', nargs='*', metavar='CASE', help=', '.join(CASES))
    selected = parser.parse_args().cases or CASES
    if set(selected) - set(CASES):
        parser.error('Unknown local case')
    for scenario in selected:
        print('Chrome', scenario, flush=True)
        # The upstream always accepts. lost/race withhold only the final browser response.
        with journey() as (fx, lab), relay(lab):
            browser(lab, scenario)
            assertions(fx['sql'], lab, scenario)
        print('PASS', scenario, 'one accepted charge, one queued payment message, downloads',
              int(scenario=='mail'), flush=True)
