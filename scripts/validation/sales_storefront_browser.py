"""Local isolated Chrome purchase and operator checks on existing pages."""
import argparse
from calendar import monthrange
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
from threading import Timer
from uuid import UUID

from sales_journey import RELEASE16, RELEASE18, SHA, journey
from sales_journey_browser import assertions
from sales_storefront_relay import relay, LEGACY, PRICING

FIXTURE = RELEASE18 if PRICING else RELEASE16


def provider_checks(sql, lab, *, before_consent):
    """Distinguish an upstream acceptance with a lost reply from a browser-side abort."""
    assert lab.mails == 1
    assert lab.requests == (0 if before_consent else 2)
    assert lab.issues == lab.charges == lab.accepted == int(not before_consent)
    assert sql('SELECT COUNT(*) FROM payment_orders') == '1'
    assert sql('SELECT COUNT(*) FROM sales_order_quote') == '1'
    assert sql('SELECT COUNT(*) FROM sales_order_consent') == str(int(not before_consent))
    assert sql("SELECT COUNT(*) FROM billing_agreements WHERE status='ACTIVE'") == '0'
    for table in ('sales_entitlement','sales_order_period','sales_payment_period','user_subscriptions','subscription_payments',
                  'licenses','sales_license_period','track_downloads'):
        assert sql('SELECT COUNT(*) FROM '+table) == '0', table
    assert sql("SELECT COUNT(*) FROM billing_mail_notices WHERE kind='PAYMENT_SUCCEEDED'") == '0'
    if before_consent:
        assert sql('SELECT COALESCE(provider_attempt,0) FROM payment_orders') == '0'
    else:
        assert sql('SELECT status FROM payment_orders') == 'PENDING_PROVIDER_CONFIRMATION'
        assert sql('SELECT provider_attempt FROM payment_orders') == '1'
        assert sql('SELECT order_id FROM payment_orders') == lab.order


def reprice_fixture(sql, lab, *, member_cycle=None):
    """Keep the original annual preview case distinct from paid member changes."""
    if member_cycle not in (None, 'YEARLY', 'MONTHLY'):
        raise ValueError('Unexpected repricing cycle')
    amount = 9900 if member_cycle == 'MONTHLY' else 99000
    if LEGACY or lab.release != FIXTURE or lab.amount != amount or not lab.own():
        raise RuntimeError('Owned stage 16 annual fixture required')
    # One SQL statement on the temporary server supplied by journey(). The paid
    # quote, payment period and entitlement remain immutable for the whole test.
    yearly = 129000 if member_cycle else 99000
    changed = sql(f"""UPDATE subscriptions s SET price_monthly=12900,price_yearly={yearly}
        WHERE DATABASE()='ats11b_sales' AND s.id=1 AND s.price_monthly=9900 AND s.price_yearly=99000
          AND s.name='STANDARD' AND s.user_type='INDIVIDUAL'
          AND EXISTS (SELECT 1 FROM ats11b_control.launch WHERE id=1
              AND BINARY release_id='{FIXTURE}' AND BINARY server_uuid=@@server_uuid)
          AND EXISTS (SELECT 1 FROM sales_payment_period r JOIN users u ON u.id=r.user_id
              WHERE r.subscription_id=s.id AND r.amount={amount} AND r.billing_cycle='{member_cycle or "YEARLY"}'
                AND r.monthly_list_price=9900 AND u.email='buyer@example.invalid');
        SELECT ROW_COUNT();""")
    assert changed == '1'
    assert sql(f'SELECT COUNT(*) FROM subscriptions WHERE id=1 AND price_monthly=12900 AND price_yearly={yearly}') == '1'


def version_fixture(sql, lab, *, annual, tomorrow=False):
    if tomorrow and not PRICING:
        raise RuntimeError('Pricing mode required')
    """Insert a price event only after a paid delivery in the owned disposable database."""
    if type(annual) is not bool:
        raise ValueError('Expected a billing cycle flag')
    cycle, paid, changed = ('YEARLY',99000,119000) if annual else ('MONTHLY',9900,11900)
    if not __debug__ or LEGACY or lab.release != FIXTURE or lab.amount != paid or not lab.own():
        raise RuntimeError('Owned stage 16 paid fixture required')
    if sql('SELECT COUNT(*) FROM subscription_price_changes') != '0':
        raise RuntimeError('Unexpected existing price event')
    result = sql(f"""INSERT INTO subscription_price_changes
        (subscription_id,billing_cycle,previous_amount,new_amount,effective_on,announced_by)
        SELECT s.id, r.billing_cycle, r.amount, {changed}, DATE(UTC_TIMESTAMP()+INTERVAL 9 HOUR){' + INTERVAL 1 DAY' if tomorrow else ''}, a.id
        FROM subscriptions s
        JOIN sales_payment_period r ON s.id=r.subscription_id
        JOIN sales_license_period l ON l.order_id=r.order_id AND l.user_id=r.user_id AND l.track_id=1
        JOIN users u ON r.user_id=u.id AND u.email='buyer@example.invalid'
        JOIN users a ON a.role='ADMIN' AND a.email='admin@example.invalid'
        WHERE DATABASE()='ats11b_sales' AND s.id=1 AND s.price_monthly=9900 AND s.price_yearly=99000
          AND s.name='STANDARD' AND s.user_type='INDIVIDUAL'
          AND r.amount={paid} AND r.billing_cycle='{cycle}' AND r.monthly_list_price=9900
          AND EXISTS (SELECT 1 FROM ats11b_control.launch WHERE id=1
              AND BINARY release_id='{FIXTURE}' AND BINARY server_uuid=@@server_uuid);
        SELECT ROW_COUNT();""")
    if result != '1':
        raise RuntimeError('Expected one price event')
    assert sql(f"""SELECT COUNT(*) FROM subscriptions s JOIN subscription_price_changes v
        ON s.id=v.subscription_id WHERE s.id=1 AND s.price_monthly=9900 AND s.price_yearly=99000
        AND v.previous_amount={paid} AND v.new_amount={changed} AND v.billing_cycle='{cycle}'""") == '1'


def next_version_fixture(sql, lab, *, annual):
    """Seed a prior acceptance for today's price, then announce tomorrow's next price."""
    cycle, paid, current, changed = ('YEARLY',99000,119000,139000) if annual else ('MONTHLY',9900,11900,13900)
    if (not __debug__ or type(annual) is not bool or not PRICING or LEGACY or lab.release != RELEASE18
            or lab.amount != paid or not lab.own()):
        raise RuntimeError('Owned pricing fixture required')
    if sql('SELECT COUNT(*) FROM subscription_price_decisions') != '0':
        raise RuntimeError('Unexpected existing decision')
    source = f"""FROM subscription_price_changes c
        JOIN subscriptions s ON s.id=c.subscription_id AND s.name='STANDARD' AND s.user_type='INDIVIDUAL'
        JOIN users a ON a.id=c.announced_by AND a.role='ADMIN' AND a.email='admin@example.invalid'
        JOIN sales_payment_period p ON p.subscription_id=c.subscription_id AND p.billing_cycle=c.billing_cycle
        JOIN sales_license_period l ON l.order_id=p.order_id AND l.user_id=p.user_id AND l.track_id=1
        JOIN users u ON u.id=p.user_id AND u.email='buyer@example.invalid'"""
    where = f"""WHERE DATABASE()='ats11b_sales' AND c.subscription_id=1 AND c.billing_cycle='{cycle}'
          AND p.amount={paid} AND c.previous_amount=p.amount AND c.new_amount={current}
          AND c.effective_on=DATE(UTC_TIMESTAMP()+INTERVAL 9 HOUR)
          AND EXISTS (SELECT 1 FROM ats11b_control.launch WHERE id=1
              AND BINARY release_id='{RELEASE18}' AND BINARY server_uuid=@@server_uuid)"""
    # A historical state fixture only. Notifications must be generated by the three real UI actions.
    if sql(f"""INSERT INTO subscription_price_decisions (change_id,owner_id,choice,recorded_at)
        SELECT c.id,u.id,'ACCEPT',c.effective_on - INTERVAL 1 DAY {source} {where};
        SELECT ROW_COUNT();""") != '1':
        raise RuntimeError('Expected one prior acceptance')
    if not lab.own() or sql(f"""INSERT INTO subscription_price_changes
        (subscription_id,billing_cycle,previous_amount,new_amount,effective_on,announced_by)
        SELECT c.subscription_id,c.billing_cycle,c.new_amount,{changed},c.effective_on + INTERVAL 1 DAY,a.id
        {source} JOIN subscription_price_decisions d ON d.owner_id=u.id AND d.change_id=c.id AND d.choice='ACCEPT'
        {where}; SELECT ROW_COUNT();""") != '1':
        raise RuntimeError('Expected one next price event')


def price_history(sql):
    return sql("""SELECT d.change_id,d.id,d.choice,d.owner_id,d.recorded_at FROM subscription_price_decisions d
        JOIN users u ON u.id=d.owner_id AND u.email='buyer@example.invalid'
        WHERE d.checkout_order IS NULL ORDER BY d.id""").splitlines()


def retry_offer_fixture(sql, lab, *, annual):
    """Seed the future offer before any download so expired delivery must fail closed."""
    cycle, paid, changed = ('YEARLY',99000,119000) if annual else ('MONTHLY',9900,11900)
    if (not __debug__ or type(annual) is not bool or not PRICING or LEGACY or lab.release != RELEASE18
            or lab.amount != paid or not lab.own()):
        raise RuntimeError('Owned pricing fixture required')
    if sql('SELECT COUNT(*) FROM subscription_price_changes') != '0':
        raise RuntimeError('Unexpected existing price event')
    if sql(f"""INSERT INTO subscription_price_changes
        (subscription_id,billing_cycle,previous_amount,new_amount,effective_on,announced_by)
        SELECT p.subscription_id,p.billing_cycle,p.amount,{changed},DATE(UTC_TIMESTAMP()+INTERVAL 9 HOUR)+INTERVAL 1 DAY,a.id
        FROM sales_payment_period p
        JOIN users u ON u.id=p.user_id AND u.email='buyer@example.invalid'
        JOIN users a ON a.role='ADMIN' AND a.email='admin@example.invalid'
        WHERE DATABASE()='ats11b_sales' AND p.subscription_id=1 AND p.plan_name='STANDARD'
          AND p.amount={paid} AND p.billing_cycle='{cycle}' AND p.monthly_list_price=9900
          AND NOT EXISTS (SELECT 1 FROM sales_license_period)
          AND EXISTS (SELECT 1 FROM ats11b_control.launch WHERE id=1
              AND BINARY release_id='{RELEASE18}' AND BINARY server_uuid=@@server_uuid);
        SELECT ROW_COUNT();""") != '1':
        raise RuntimeError('Expected one retry price event')


# Used only inside the guarded, disposable trial transactions below.
AGE_INITIAL_ORDER = """
        UPDATE sales_order_quote SET next_date=@e,quoted_at=TIMESTAMP(@s,'09:58:00'),
            expires_at=TIMESTAMP(@s,'10:13:00') WHERE user_id=@uid;
        UPDATE sales_order_consent c JOIN sales_order_quote q ON q.quote_id=c.quote_id
            SET c.accepted_at=TIMESTAMP(@s,'09:59:00') WHERE q.user_id=@uid;
        UPDATE sales_order_period SET starts_on=@s,ends_on=@e WHERE user_subscription_id=@sid;
        UPDATE sales_payment_period SET starts_on=@s,ends_on=@e,approved_at=@a,
            confirmed_kst=TIMESTAMP(@s,'10:00:01') WHERE user_id=@uid;
        UPDATE sales_entitlement SET valid_from=@s,valid_until=@e,cycle_start=@s WHERE user_subscription_id=@sid;
        UPDATE user_subscriptions SET started_at=@s,expires_at=@e WHERE id=@sid AND user_id=@uid;
        UPDATE billing_agreements SET next_billing_at=@e,renewal_retry_at=@today,
            last_charged_at=TIMESTAMP(@s,'10:00:00') WHERE id=@bid AND user_id=@uid;
        UPDATE payment_orders SET created_at=TIMESTAMP(@s,'09:58:00'),confirmed_at=TIMESTAMP(@s,'10:00:01'),
            expires_at=TIMESTAMP(@s,'10:13:00'),provider_payload=JSON_SET(provider_payload,'$.approvedAt',@a)
            WHERE id=@oid AND user_id=@uid;
        UPDATE subscription_payments SET created_at=TIMESTAMP(@s,'10:00:01') WHERE payment_order_id=@oid;
"""


def retry_fixture(sql, lab, *, annual):
    """Move only the disposable buyer's completed order timeline into the retry window."""
    cycle, paid, interval = ('YEARLY',99000,'YEAR') if annual else ('MONTHLY',9900,'MONTH')
    if (not __debug__ or type(annual) is not bool or not PRICING or LEGACY or lab.release != RELEASE18
            or lab.amount != paid or not lab.own()):
        raise RuntimeError('Owned pricing fixture required')
    # Keep payment evidence coherent. On shorter months choose the nearest valid anniversary.
    result=sql(f"""START TRANSACTION;
        SET @today=DATE(UTC_TIMESTAMP()+INTERVAL 9 HOUR);
        SET @s=DATE_SUB(@today-INTERVAL 1 DAY,INTERVAL 1 {interval});
        SET @e=DATE_ADD(@s,INTERVAL 1 {interval});
        SET @a=CONCAT(DATE(@s),'T01:00:00Z');
        SELECT o.id,o.user_id,o.user_subscription_id,o.billing_agreement_id,c.id,d.id
          INTO @oid,@uid,@sid,@bid,@cid,@did FROM payment_orders o
        JOIN users u ON u.id=o.user_id AND u.email='buyer@example.invalid'
        JOIN subscription_price_changes c ON c.subscription_id=o.subscription_id AND c.billing_cycle=o.billing_cycle
            AND c.previous_amount=o.amount AND c.effective_on=@today+INTERVAL 1 DAY
        JOIN subscription_price_decisions d ON d.change_id=c.id AND d.owner_id=u.id
            AND d.choice='ACCEPT' AND d.checkout_order IS NULL
        JOIN billing_mail_notices m ON m.user_id=u.id AND m.kind='CHANGE_CONFIRMED'
            AND m.event_key=CONCAT('price-decision-',d.id) AND m.status='PENDING'
            AND LOCATE(CAST(c.effective_on AS CHAR),m.details)>0
        WHERE DATABASE()='ats11b_sales' AND o.subscription_id=1 AND o.amount={paid}
          AND o.billing_cycle='{cycle}' AND o.status='DONE' AND o.purpose='SUBSCRIBE'
          AND @e BETWEEN @today-INTERVAL 3 DAY AND @today-INTERVAL 1 DAY
          AND NOT EXISTS (SELECT 1 FROM sales_license_period)
          AND EXISTS (SELECT 1 FROM ats11b_control.launch WHERE id=1
              AND BINARY release_id='{RELEASE18}' AND BINARY server_uuid=@@server_uuid)
        FOR UPDATE;
        {AGE_INITIAL_ORDER}
        UPDATE subscription_price_changes SET effective_on=@e WHERE id=@cid;
        UPDATE subscription_price_decisions SET recorded_at=DATE_SUB(@e,INTERVAL 1 DAY)
            WHERE id=@did AND owner_id=@uid;
        SELECT ROW_COUNT(),DATE(@e); COMMIT;""").split()
    if len(result)!=2 or result[0]!='1' or not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}',result[1]):
        raise RuntimeError('Expected one retry timeline')
    return result[1]


def cancelled_fixture(sql, lab):
    """Model the persisted state of a stopped renewal with the paid term intact."""
    if not __debug__ or LEGACY or lab.release != FIXTURE or lab.amount != 99000 or not lab.own():
        raise RuntimeError('Owned annual fixture required')
    result = sql(f"""UPDATE user_subscriptions s
        JOIN billing_agreements b ON b.user_id=s.user_id AND b.status='ACTIVE'
        JOIN users u ON u.id=s.user_id AND u.email='buyer@example.invalid'
        JOIN sales_payment_period r ON r.user_subscription_id=s.id AND r.user_id=s.user_id
        JOIN sales_license_period l ON l.order_id=r.order_id AND l.user_id=r.user_id AND l.track_id=1
        SET s.status='CANCELLED', b.status='CANCELLED', b.cancelled_at=UTC_TIMESTAMP(6)+INTERVAL 9 HOUR,
            b.renewal_retry_at=NULL
        WHERE DATABASE()='ats11b_sales' AND s.subscription_id=1 AND s.status='ACTIVE'
          AND s.billing_cycle='YEARLY' AND r.amount=99000 AND s.expires_at=r.ends_on
          AND s.expires_at>=DATE(UTC_TIMESTAMP()+INTERVAL 9 HOUR)
          AND EXISTS (SELECT 1 FROM ats11b_control.launch WHERE id=1
              AND BINARY release_id='{FIXTURE}' AND BINARY server_uuid=@@server_uuid);
        SELECT ROW_COUNT();""")
    if result != '2':
        raise RuntimeError('Expected one agreement and one subscription')


def delivery_snapshot(sql, *, original=False):
    # Only last_delivery_at can move when the same license is used a second time.
    snapshot = sql("""SELECT l.license_code, l.license_id, l.user_id, l.track_id, l.quote_id, l.order_id,
        l.starts_on, l.ends_on, l.recorded_at, l.audio_generation, l.audio_sha256, l.isrc,
        l.rights_version, l.terms_version, HEX(l.rights_scope), d.id, d.downloaded_at
        FROM sales_license_period l JOIN track_downloads d ON d.user_id=l.user_id AND d.track_id=l.track_id"""
        + (' WHERE l.quote_id IS NOT NULL' if original else ''))
    assert UUID(snapshot.split()[0]).version == 4
    return snapshot


def check_anniversary(today, annual):
    # No previous calendar-month/year purchase could have a due date on some month ends.
    previous = today.replace(day=1) - timedelta(days=1)
    year,month = (today.year-1,today.month) if annual else (previous.year,previous.month)
    if today.day > monthrange(year,month)[1]:
        raise RuntimeError('No exact prior calendar anniversary today (KST). Run on days 1-28.')


def renew_due(sql, lab, annual):
    """Age only the owned purchase. Preserve today's real download and original mock payment key."""
    cycle, paid, interval = ('YEARLY',99000,'YEAR') if annual else ('MONTHLY',9900,'MONTH')
    if (not __debug__ or type(annual) is not bool or not PRICING or LEGACY or lab.release != RELEASE18
            or lab.amount != paid or not lab.own()):
        raise RuntimeError('Owned pricing fixture required')
    result = sql(f"""START TRANSACTION;
        SET @today=DATE(UTC_TIMESTAMP()+INTERVAL 9 HOUR);
        SET @s=DATE_SUB(@today,INTERVAL 1 {interval});
        SET @e=DATE_ADD(@s,INTERVAL 1 {interval});
        SET @a=CONCAT(DATE(@s),'T01:00:00Z');
        SELECT o.id,o.user_id,o.user_subscription_id,o.billing_agreement_id
          INTO @oid,@uid,@sid,@bid FROM payment_orders o
        JOIN users u ON u.id=o.user_id AND u.email='buyer@example.invalid'
        JOIN sales_license_period l ON l.order_id=o.order_id AND l.user_id=u.id AND l.track_id=1
          AND DATE(l.recorded_at)=@today AND l.starts_on=@today
        WHERE DATABASE()='ats11b_sales' AND o.subscription_id=1 AND o.amount={paid}
          AND o.billing_cycle='{cycle}' AND o.status='DONE' AND o.purpose='SUBSCRIBE'
          AND @e=@today AND EXISTS (SELECT 1 FROM ats11b_control.launch WHERE id=1
              AND BINARY release_id='{RELEASE18}' AND BINARY server_uuid=@@server_uuid)
        FOR UPDATE;
        {AGE_INITIAL_ORDER}
        UPDATE billing_agreements SET renewal_retry_at=NULL WHERE id=@bid AND user_id=@uid;
        UPDATE sales_license_period SET starts_on=@s,ends_on=@e WHERE user_id=@uid AND track_id=1;
        SELECT ROW_COUNT(); COMMIT;""")
    if result != '1':
        raise RuntimeError('Expected one exact calendar anniversary on owned license')
    prior = delivery_snapshot(sql)
    lab.renew_once()
    assert prior == delivery_snapshot(sql)
    return prior


def renewal_checks(sql, lab, annual, prior, delivered):
    assert lab.own() and lab.requests == 3 and lab.issues == lab.mails == 1
    assert lab.charges == lab.accepted == len(lab.attempts) == 2 and not lab.deletes
    assert all(len(set(column)) == 2 for column in zip(*lab.attempts))
    for table in ('licenses','track_downloads','billing_agreements','user_subscriptions',
                  'sales_order_quote','sales_order_consent','sales_order_period'):
        assert sql('SELECT COUNT(*) FROM '+table) == '1', table
    for table in ('payment_orders','subscription_payments','sales_payment_period','sales_entitlement',
                  'billing_mail_notices'):
        assert sql('SELECT COUNT(*) FROM '+table) == '2', table
    assert sql('SELECT COUNT(*) FROM sales_license_period') == str(1+int(delivered))
    interval = 'YEAR' if annual else 'MONTH'
    rows = sql(f"""SELECT o.order_id,r.starts_on,r.ends_on,o.purpose,o.pg_transaction_id
        FROM payment_orders o JOIN users u ON u.id=o.user_id AND u.email='buyer@example.invalid'
        JOIN subscription_payments p ON p.payment_order_id=o.id AND p.pg_transaction_id=o.pg_transaction_id
            AND p.payment_status='DONE' AND p.amount=o.amount AND p.user_id=u.id
        JOIN sales_payment_period r ON r.order_id=o.order_id AND r.purpose=o.purpose AND r.amount=o.amount
            AND r.ends_on=DATE_ADD(r.starts_on,INTERVAL 1 {interval}) AND r.user_id=u.id
        JOIN billing_mail_notices m ON m.event_key=o.order_id AND m.kind='PAYMENT_SUCCEEDED'
            AND m.status='PENDING' AND m.user_id=u.id
        WHERE o.amount={lab.amount} AND o.status='DONE' AND o.provider_attempt=1 ORDER BY o.id""")
    old,new = [row.split() for row in rows.splitlines()]
    assert old[3]=='SUBSCRIBE' and new[3]=='RENEWAL' and old[2]==new[1] and old[4]!=new[4]
    assert [old[0],new[0]] == [attempt[0] for attempt in lab.attempts]
    assert sql("""SELECT COUNT(*) FROM billing_agreements b JOIN user_subscriptions s ON s.user_id=b.user_id
        JOIN sales_entitlement e ON e.user_subscription_id=s.id AND e.valid_until=s.expires_at
        JOIN sales_entitlement a ON a.replaced_by=e.order_id AND a.user_subscription_id=s.id
        WHERE b.next_billing_at=s.expires_at AND b.status='ACTIVE' AND s.status='ACTIVE'
          AND b.failure_count=0 AND b.renewal_retry_at IS NULL AND e.replaced_by IS NULL
          AND e.valid_from=DATE(UTC_TIMESTAMP()+INTERVAL 9 HOUR)
          AND a.valid_until=e.valid_from-INTERVAL 1 DAY""") == '1'
    if delivered:
        assert prior == delivery_snapshot(sql, original=True)
        assert sql(f"""SELECT COUNT(*) FROM sales_license_period l
            JOIN licenses x ON x.id=l.license_id AND x.user_id=l.user_id AND x.license_code=l.license_code
            JOIN sales_payment_period p ON p.order_id=l.order_id AND p.user_id=l.user_id
              AND l.starts_on=p.starts_on AND l.ends_on=p.ends_on
            WHERE l.track_id=x.track_id AND l.track_id=1 AND l.audio_sha256='{SHA}'""") == '2'
    return [old[:3],new[:3]]


def renewal_control_checks(sql, lab, status, prior):
    assert lab.requests == 2 and lab.issues == lab.charges == lab.accepted == lab.mails == 1
    assert sql("SELECT order_id FROM payment_orders") == lab.order
    for table in ('sales_order_quote','sales_order_consent','sales_order_period','subscription_payments',
                  'sales_payment_period','sales_entitlement','billing_agreements','user_subscriptions',
                  'licenses','sales_license_period','track_downloads'):
        assert sql("SELECT COUNT(*) FROM "+table) == '1', table
    assert delivery_snapshot(sql) == prior[0]
    assert sql("SELECT * FROM sales_order_quote") == prior[1]
    assert sql("SELECT * FROM sales_order_consent") == prior[2]
    assert sql("SELECT * FROM sales_payment_period") == prior[3]
    assert sql(f"""SELECT COUNT(*) FROM users u
        JOIN payment_orders o ON o.user_id=u.id AND o.status='DONE' AND o.provider_attempt=1
        JOIN subscription_payments p ON p.user_id=u.id AND p.payment_order_id=o.id
          AND p.amount=o.amount AND p.payment_status='DONE'
        JOIN sales_payment_period r ON r.order_id=o.order_id AND r.user_id=u.id AND r.amount=p.amount
        JOIN user_subscriptions s ON s.id=r.user_subscription_id AND s.user_id=u.id
          AND s.started_at=r.starts_on AND s.expires_at=r.ends_on AND s.billing_cycle=r.billing_cycle
        JOIN sales_entitlement e ON e.user_subscription_id=s.id AND e.order_id=o.order_id
          AND e.revoked=0 AND e.valid_from=s.started_at AND e.valid_until=s.expires_at
        JOIN billing_agreements b ON b.user_id=u.id AND b.next_billing_at=s.expires_at
          AND b.status=s.status AND (b.cancelled_at IS NOT NULL)=(s.status='CANCELLED')
          AND b.renewal_retry_at IS NULL AND b.failure_count=0
        WHERE u.email='buyer@example.invalid' AND s.status='{status}'""") == '1'
    expected = ['PAYMENT_SUCCEEDED','CANCELLATION_REQUESTED']
    if status == 'ACTIVE':
        expected.append('CHANGE_CONFIRMED')
    assert sql("SELECT COUNT(*) FROM billing_mail_notices") == str(len(expected))
    notices = sql("""SELECT m.kind,m.id,m.event_key FROM billing_mail_notices m
        JOIN users u ON u.id=m.user_id AND u.email='buyer@example.invalid'
        WHERE m.status='PENDING' ORDER BY m.id""").splitlines()
    assert [row.split()[0] for row in notices] == expected
    return notices


def purchase_snapshot(sql):
    return tuple(sql('SELECT * FROM '+table) for table in (
        'payment_orders','sales_order_quote','sales_order_consent','sales_order_period',
        'sales_payment_period','sales_entitlement','user_subscriptions','subscription_payments',
        'billing_agreements','licenses','sales_license_period','track_downloads'))


def withdrawal_checks(sql, lab, before):
    assert lab.requests == 2 and lab.issues == lab.charges == lab.accepted == lab.mails == 1
    assert purchase_snapshot(sql) == before
    assert sql("SELECT COUNT(*) FROM questions") == sql("SELECT COUNT(*) FROM answers") == '1'
    assert sql("""SELECT COUNT(*) FROM questions q JOIN users u ON u.id=q.user_id
        JOIN answers a ON a.question_id=q.id JOIN users op ON op.id=a.user_id
        WHERE u.email='buyer@example.invalid' AND op.email='admin@example.invalid'
        AND q.category='PRIVACY_DELETION' AND q.is_public=0 AND q.status='IN_PROGRESS'
        AND a.content='WI127 review pending'""") == '1'
    assert sql('SELECT COUNT(*) FROM billing_mail_notices') == '4'
    notices = sql("""SELECT m.kind FROM billing_mail_notices m CROSS JOIN questions q
        JOIN answers a ON a.question_id=q.id WHERE m.status='PENDING'
        AND LOCATE(q.title,m.details)=0 AND LOCATE(q.content,m.details)=0
        AND LOCATE(a.content,m.details)=0 AND m.details NOT LIKE '%@%'
        AND m.details NOT LIKE '%Buyer14%' AND (
          (m.kind='OPERATOR_INQUIRY' AND m.user_id IS NULL AND m.event_key=CONCAT('question:',q.id))
          OR (m.user_id=q.user_id AND (
              (m.kind='INQUIRY_RECEIVED' AND m.event_key=CONCAT('question:',q.id))
              OR (m.kind='INQUIRY_ANSWERED' AND m.event_key=CONCAT('question-answer:',a.id)))))
        ORDER BY m.kind+0""")
    assert sorted(notices.split()) == ['INQUIRY_ANSWERED','INQUIRY_RECEIVED','OPERATOR_INQUIRY']


def run(fx, lab, case):
    sql = fx['sql']
    env = {k: os.environ[k] for k in ('SystemRoot','TEMP','TMP','PATH','USERPROFILE',
           'LOCALAPPDATA','APPDATA','ProgramFiles','ProgramFiles(x86)','PLAYWRIGHT_MODULE')
           if k in os.environ}
    child = Path(__file__).with_suffix('.cjs').resolve()
    with subprocess.Popen(['node', str(child)], cwd=child.parent, env=env, stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding='ascii') as proc:
        watchdog = Timer(240, proc.kill)
        watchdog.start()
        try:
            def send(payload):
                proc.stdin.write(json.dumps(payload)+'\n')
                proc.stdin.flush()

            send(['At!'+secrets.token_hex(8)+'Z2!', fx['LOGIN'], SHA, case, LEGACY, PRICING])
            annual = case.startswith('annual')
            provider = case in ('provider','annual-provider')
            repriced = case in ('annual-reprice','monthly-reprice')
            cancelled = case == 'annual-cancelled'
            revision = case in ('annual-revision','monthly-revision')
            retry = case in ('annual-retry','monthly-retry')
            decisions = revision or case in ('annual-decision','monthly-decision')
            initial_history = final_history = None
            versioned = decisions or cancelled or case in ('annual-version','monthly-version')
            first_delivery = None
            renewal = case in ('monthly-renew','annual-renew')
            control = case in ('annual-resume','monthly-resume')
            withdrawal = case == 'monthly-withdrawal'
            delivery = withdrawal or control or renewal or repriced or versioned or case in ('annual','annual-mobile','mail','mobile')
            middle = ['PROOF'] if delivery else (['PRECHECK'] if provider else [])
            if control:
                middle.extend(['CANCELLED','ACTIVE'])
            if renewal:
                middle.append('RENEW')
            if retry:
                middle = ['RETRY_OFFER','RETRY_DUE','RETRY_HISTORY']
            if repriced:
                middle.insert(0,'MEMBER_REPRICE')
            if versioned:
                middle.insert(0,'MEMBER_VERSION')
            if case == 'annual':
                middle.append('REPRICE')
            milestones = ['TOKEN', *middle, 'OK']
            for line in proc.stdout:
                result = line.strip()
                if result.startswith(('STEP ', 'STATUS ', 'FAIL ')):
                    assert re.fullmatch('[A-Za-z0-9 /._-]{1,110}', result)
                    print(result, flush=True)
                    continue
                assert milestones and result == milestones.pop(0)
                if result == 'TOKEN':
                    send(lab.token())
                elif result == 'PRECHECK':
                    provider_checks(sql, lab, before_consent=True)
                    send(True)
                elif result == 'RETRY_OFFER':
                    assertions(sql, lab, 'before_delivery', annual=annual)
                    retry_offer_fixture(sql, lab, annual=annual)
                    send(True)
                elif result == 'RETRY_DUE':
                    assert len(price_history(sql)) == 1
                    due = retry_fixture(sql, lab, annual=annual)
                    initial_history = price_history(sql)
                    send(due)
                elif result == 'RETRY_HISTORY':
                    final_history = price_history(sql)
                    assert len(final_history) == 2 and final_history[:1] == initial_history
                    send([row.split()[:3] for row in final_history])
                elif result == 'MEMBER_REPRICE':
                    assertions(sql, lab, 'before_delivery', annual=annual)
                    reprice_fixture(sql, lab, member_cycle='YEARLY' if annual else 'MONTHLY')
                    send(True)
                elif result == 'MEMBER_VERSION':
                    assertions(sql, lab, 'mail', annual=annual)
                    first_delivery = delivery_snapshot(sql)
                    if cancelled:
                        cancelled_fixture(sql, lab)
                    version_fixture(sql, lab, annual=annual, tomorrow=decisions and not revision)
                    if revision:
                        next_version_fixture(sql, lab, annual=annual)
                    if decisions:
                        initial_history = price_history(sql)
                        assert len(initial_history) == int(revision)
                    send(True)
                elif result in ('CANCELLED','ACTIVE'):
                    observed = renewal_control_checks(sql,lab,result,prior)
                    if result == 'ACTIVE':
                        assert notices == observed[:2]
                    notices = observed
                    send(True)
                elif result == 'PROOF':
                    assertions(sql, lab, 'mail', annual=annual, cancelled=cancelled, decisions=decisions, revision=revision)
                    if withdrawal:
                        before = purchase_snapshot(sql)
                    if control:
                        prior = (delivery_snapshot(sql),sql("SELECT * FROM sales_order_quote"),
                                 sql("SELECT * FROM sales_order_consent"),sql("SELECT * FROM sales_payment_period"))
                    if versioned:
                        assert first_delivery == delivery_snapshot(sql)
                    if decisions:
                        final_history = price_history(sql)
                        assert len(final_history) == 3 + int(revision)
                        assert final_history[:int(revision)] == initial_history
                        send([row.split()[:3] for row in final_history])
                    send(sql("""SELECT o.order_id,l.license_code,l.license_id,o.user_id,p.id,l.starts_on,l.ends_on
                             FROM payment_orders o JOIN sales_license_period l
                             ON o.order_id=l.order_id AND o.user_id=l.user_id
                             JOIN subscription_payments p ON p.payment_order_id=o.id""").split())
                elif result == 'RENEW':
                    first_delivery = renew_due(sql,lab,annual)
                    send(renewal_checks(sql,lab,annual,first_delivery,False))
                elif result == 'REPRICE':
                    reprice_fixture(sql, lab)
                    send(True)
            assert not milestones and proc.wait(10) == 0
            if withdrawal:
                withdrawal_checks(sql,lab,before)
                print('PASS',case,'one private ticket, one answer, three inquiry notices, unchanged purchase',flush=True)
                return
            if control:
                assert notices == renewal_control_checks(sql,lab,'ACTIVE',prior)
                print('PASS',case,'one charge, payment and cancellation notices, unchanged paid license',flush=True)
                return
            if renewal:
                renewal_checks(sql,lab,annual,first_delivery,True)
                print('PASS',case,'two mock approvals, two pending notices, one UUID, two periods',flush=True)
                return
            if provider:
                provider_checks(sql, lab, before_consent=False)
                print('PASS',case,'pending after one accepted charge, no grants, license or success notice',flush=True)
                return
            assertions(sql, lab, 'mail' if delivery else case, annual=annual, cancelled=cancelled, decisions=decisions, revision=revision, retry=retry)
            if decisions or retry:
                assert price_history(sql) == final_history
            if versioned:
                assert first_delivery == delivery_snapshot(sql)
            print('PASS',case,'one charge, subscription, queued success notice, licenses',int(delivery),flush=True)
        finally:
            watchdog.cancel()
            if proc.poll() is None:
                proc.kill()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cases',nargs='*')
    allowed = ['mail','lost','race','provider','mobile']
    if not LEGACY:
        allowed.extend(['annual','annual-mobile','annual-provider','annual-race','annual-reprice','monthly-reprice',
                        'annual-version','monthly-version','annual-cancelled'])
    if PRICING:
        allowed.append('monthly-withdrawal')
        allowed.extend(['annual-decision','monthly-decision','annual-revision','monthly-revision',
                        'annual-retry','monthly-retry','monthly-renew','annual-renew','monthly-resume','annual-resume'])
    cases = parser.parse_args().cases or allowed
    if not set(cases) <= set(allowed):
        parser.error('Use ' + ', '.join(allowed))
    for scenario in cases:
        if scenario.endswith('-renew'):
            check_anniversary(datetime.now(timezone(timedelta(hours=9))).date(), scenario.startswith('annual'))
        print('Chrome',scenario,flush=True)
        with journey('lost' if scenario in ('provider','annual-provider') else 'success', stage16=not LEGACY, pricing=PRICING,
                     annual=scenario.startswith('annual'), renew=scenario.endswith('-renew')) as (fixture, responder), relay(responder):
            run(fixture, responder, scenario)
