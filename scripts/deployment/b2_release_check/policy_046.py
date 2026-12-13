"""WI046. Private in-memory B2 TEST bindings. No live operations.

Pair only with the exact WI046 app, sender and approved prior baseline checks.
The application cap is independent of the provider's pooled free allowance.
"""
import hashlib
import json
import re


APP = '39825b9c50787f6874ab4a4e826f9c499e97d6f290b194d1cb2d133d036bb876'


def require(ok):
    if not ok:
        raise ValueError('B2_BINDING_HOLD')


def relay_policy(contact, *, approved_contact_sha):
    require(type(contact) is str and re.fullmatch(r'[a-z0-9._%+-]{1,64}@gmail\.com', contact)
            and hashlib.sha256(contact.encode('ascii')).hexdigest() == approved_contact_sha)
    return dict(activation='SALES_MAIL_APPROVED', recipientPolicy='application', recipientHashes=[],
                billingNotices=True, operationalNotices=True, operatorRecipientHash=approved_contact_sha,
                monthlyLimit=500, recipientDailyLimit=15, minimumIntervalSeconds=5)


def bindings(baseline, private, pins, *, consent, manifest, app_sha, sender_sha, approved_sender_sha):
    """Use verified runtime.py and artifact bytes. Never output this tuple to logs."""
    require(app_sha == APP and type(sender_sha) is str and re.fullmatch('[0-9a-f]{64}',sender_sha)
            and sender_sha == approved_sender_sha)
    env = baseline.overlay(private, pins, consent=consent, manifest=manifest)
    for role, tag in (('CLIENT', 'ck'), ('SECRET', 'sk')):
        require(re.fullmatch('test_' + tag + '_[a-zA-Z0-9_-]{8,200}', env['TOSS_' + role + '_KEY']))
    contact_key = 'APP_MAIL_BILLING_CONTACT_EMAIL'
    policy = relay_policy(env[contact_key], approved_contact_sha=pins[contact_key])
    env['APP_MAIL_CAMPAIGNS_DISPATCH_ENABLED'] = 'true'
    return env, json.dumps(policy, sort_keys=True, separators=(',', ':')).encode('ascii')
