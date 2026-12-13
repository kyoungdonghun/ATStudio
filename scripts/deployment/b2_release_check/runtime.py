"""Pure B2 TEST overlays. No filesystem, network, process, logging or activation.

The caller owns the base JVM, credentials, field provenance, independent approval
pins, billable usage, single writer, mailbox and receipt checks. Never log output.
"""
import hashlib
import hmac
import json
import re

SITE = 'https://atmusic.co.kr'
JAR = '/opt/atstudio/releases/20261212-b2-test/app.jar'
LEDGER = '/var/lib/atstudio-b2-authority/exclusions.v1'
MODE = {
    'app.listening.enabled': False, 'app.listening.pilot-enabled': False,
    'app.auth.password-login.enabled': True, 'app.consent.policy.bind-at-signup': True,
    'app.background-tasks.enabled': True, 'app.background-tasks.audio-only': False,
    'app.background-tasks.capture-control-only': False, 'app.audio.worker-enabled': True,
    'app.storage.capture-control-enabled': True, 'app.bootstrap.test-users.enabled': False,
    'app.mail.transport': 'smtp', 'app.mail.smtp-external-delivery': True,
    'spring.mail.properties.mail.smtp.auth': True, 'app.mail.billing.enabled': True,
    'app.mail.billing.dispatch-enabled': True, 'spring.sql.init.mode': 'never',
    'spring.jpa.hibernate.ddl-auto': 'validate',
}
POLICIES = {'terms': 'TERMS_OF_SERVICE', 'privacy': 'PRIVACY_COLLECTION_AND_USE',
            'marketing': 'MARKETING'}
PREFIX = 'APP_CONSENT_POLICY_'
PRIVATE = {'PAYMENT_BILLING_KEY_ACTIVE_KEY_ID', 'PAYMENT_BILLING_KEY_0_ID',
           'PAYMENT_BILLING_KEY_0_SECRET', 'TOSS_CLIENT_KEY', 'TOSS_SECRET_KEY',
           'APP_MAIL_BILLING_CONTACT_EMAIL', 'MAIL_PASSWORD'}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(text):
    return hashlib.sha256(text.encode('utf8')).hexdigest()


def fingerprint(obj):
    return sha(json.dumps(obj, sort_keys=True, separators=(',', ':')))


def match(value, pin, reason):
    require(type(pin) is str and re.fullmatch('[a-f0-9]{64}', pin)
            and hmac.compare_digest(value, pin), reason)


def launch_args(bridge, continuity):
    """Return the reviewed public argv suffix. Do not inherit B1 --app.* overrides."""
    require(type(bridge) is str and re.fullmatch('/var/lib/atstudio-online-trial/[a-f0-9]{32}/mailbox', bridge)
            and continuity == bridge.removesuffix('mailbox') + 'continuity', 'CONTINUITY_PATHS')
    props = {k: str(v).lower() for k, v in MODE.items()}
    props.update({'app.storage.capture-control-path': bridge,
                  'app.storage.continuity-state-path': continuity,
                  'app.storage.public-path': '/srv/atstudio/public',
                  'app.storage.private-path': '/srv/atstudio/private', 'app.b2.trial-ledger': LEDGER})
    return ('-jar', JAR, *(f'--{key}={value}' for key, value in props.items()))


def relay_policy(contact, limits, *, approved_pin, remaining_free):
    """Remaining free units must exclude other senders, reservations and pending claims."""
    require(type(contact) is str and re.fullmatch(r'[a-z0-9._%+-]{1,64}@gmail\.com', contact), 'CONTACT')
    require(type(limits) is dict and set(limits) == {'monthlyLimit', 'recipientDailyLimit', 'minimumIntervalSeconds'}
            and all(type(x) is int and x > 0 for x in limits.values())
            and type(remaining_free) is int and limits['recipientDailyLimit'] <= limits['monthlyLimit']
            <= remaining_free, 'MAIL_BUDGET')
    policy = dict(activation='SALES_MAIL_APPROVED', recipientPolicy='application', recipientHashes=[],
                  billingNotices=True, operationalNotices=True, operatorRecipientHash=sha(contact), **limits)
    match(fingerprint(policy), approved_pin, 'MAIL_POLICY')
    return policy


def verify_policy(values, manifest, approved_pin):
    require(type(values) is dict and type(manifest) is dict and set(manifest) == {
        'versions', 'notice_sha256', 'effective', 'marketing_valid_days', 'digest'}, 'POLICY_SHAPE')
    match(fingerprint({k: v for k, v in manifest.items() if k != 'digest'}), approved_pin, 'POLICY_DIGEST')
    require(manifest['digest'] == approved_pin and set(manifest['versions']) == set(POLICIES)
            and values.get(PREFIX + 'BIND_AT_SIGNUP') == 'true'
            and values.get(PREFIX + 'MARKETING_VALID_DAYS') == str(manifest['marketing_valid_days'])
            and len(values) == 2 + 2 * len(POLICIES), 'POLICY_FIELDS')
    for name, suffix in POLICIES.items():
        text = values.get(PREFIX + suffix + '_TEXT')
        version = values.get(PREFIX + suffix + '_VERSION')
        require(type(text) is str and 0 < len(text.encode()) <= 98304
                and not any(x in text for x in ('\r', '\0', '$' + '{', '#{'))
                and type(version) is str and re.fullmatch(r'[A-Za-z0-9._-]{1,35}', version)
                and version + '@' + sha(text) == manifest['versions'][name], 'POLICY_DRIFT')


def overlay(private, pins, *, consent, manifest):
    """Only the new fields. Merge with explicitly reviewed DB/JWT and OS settings.

    Never inherit ambient provider credentials or unreviewed overrides.
    """
    require(type(private) is dict and set(private) == PRIVATE and type(pins) is dict
            and set(pins) == PRIVATE | {'policy'}, 'PRIVATE_FIELDS')
    for name, value in private.items():
        require(type(value) is str and value.strip() == value and 1 <= len(value) <= 2048
                and value.isprintable() and not any(x in value for x in ('$' + '{', '#{'))
                and not value.startswith(('__', 'REPLACE_WITH_'))
                and value.lower() not in ('change_me', 'changeme'), 'PRIVATE_VALUE')
        match(sha(value), pins[name], 'PRIVATE_PIN')
    require(re.fullmatch('test_ck_[A-Za-z0-9_-]+', private['TOSS_CLIENT_KEY'])
            and re.fullmatch('test_sk_[A-Za-z0-9_-]+', private['TOSS_SECRET_KEY']), 'TEST_ONLY')
    key_id = private['PAYMENT_BILLING_KEY_ACTIVE_KEY_ID']
    require(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,63}', key_id)
            and key_id == private['PAYMENT_BILLING_KEY_0_ID'], 'BILLING_KEYRING')
    require(re.fullmatch('[A-Za-z0-9_-]{43}', private['MAIL_PASSWORD'])
            and len({private[k] for k in ('MAIL_PASSWORD', 'PAYMENT_BILLING_KEY_0_SECRET',
                                           'TOSS_SECRET_KEY')}) == 3, 'PRIVATE_SEPARATION')
    contact = private['APP_MAIL_BILLING_CONTACT_EMAIL']
    require(re.fullmatch(r'[a-z0-9._%+-]{1,64}@gmail\.com', contact), 'CONTACT')
    verify_policy(consent, manifest, pins['policy'])
    return dict(private, **consent, SERVER_ADDRESS='127.0.0.1', SERVER_PORT='18081',
                SERVER_FORWARD_HEADERS_STRATEGY='none', SERVER_TOMCAT_ACCESSLOG_ENABLED='false',
                SPRING_SQL_INIT_MODE='never', SPRING_JPA_HIBERNATE_DDL_AUTO='validate',
                APP_BASE_URL=SITE, CORS_ALLOWED_ORIGINS=SITE, SWAGGER_ENABLED='false',
                APP_ACCEPTANCE_ENABLED='false', APP_BOOTSTRAP_TEST_USERS_ENABLED='false',
                APP_SECURITY_RATE_LIMIT_ENABLED='true', APP_SECURITY_TRUSTED_CLIENT_IDENTITY_ENABLED='true',
                APP_SECURITY_TRUSTED_PROXY_ADDRESSES='127.0.0.1', APP_STORAGE_MUTATION_ADMISSION_ENABLED='true',
                APP_STORAGE_REQUIRE_EXPLICIT_ROOTS='true', APP_STORAGE_INTEGRITY_AUDIT_ON_STARTUP='true',
                APP_STORAGE_INTEGRITY_STRICT_ON_STARTUP='true', APP_AUDIO_FFMPEG_PATH='/usr/bin/ffmpeg',
                TOSS_BILLING_AUTH_SUCCESS_URL=SITE + '/subscriptions/checkout/success',
                TOSS_BILLING_AUTH_FAIL_URL=SITE + '/subscriptions/checkout/fail',
                APP_AUTH_PASSWORD_LOGIN_ENABLED='true', MAIL_HOST='127.0.0.1', MAIL_PORT='19125',
                MAIL_FROM='noreply@atmusic.co.kr', MAIL_USERNAME='atstudio-app',
                MAIL_SMTP_AUTH='true', MAIL_SMTP_STARTTLS='false', APP_MAIL_TRANSPORT='smtp',
                APP_MAIL_SMTP_EXTERNAL_DELIVERY='true', APP_MAIL_BILLING_ENABLED='true',
                APP_MAIL_BILLING_DISPATCH_ENABLED='true', PAYMENT_OPERATIONS_OPERATOR_EMAIL=contact,
                PAYMENT_RECONCILIATION_NOTIFICATION_ENABLED='true', APP_MAIL_CAMPAIGNS_DISPATCH_ENABLED='false')
