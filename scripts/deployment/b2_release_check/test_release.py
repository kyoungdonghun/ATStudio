"""WI041. Synthetic local inputs, no provider or host settings loaded."""
import re
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import assemble
import public_routes
import runtime as rt
import test_b2_nginx as nginx
import toss_sales_preflight


class Release(unittest.TestCase):
    def setUp(self):
        self.contact = 'fixture' + '@gmail.com'
        self.private = dict(TOSS_CLIENT_KEY='test_ck_fixture', TOSS_SECRET_KEY='test_sk_fixture',
                            PAYMENT_BILLING_KEY_ACTIVE_KEY_ID='key-1', PAYMENT_BILLING_KEY_0_ID='key-1',
                            PAYMENT_BILLING_KEY_0_SECRET='k' * 64, MAIL_PASSWORD='m' * 43,
                            APP_MAIL_BILLING_CONTACT_EMAIL=self.contact)
        self.pins = {key:rt.sha(value) for key, value in self.private.items()}
        self.consent = {rt.PREFIX+'BIND_AT_SIGNUP':'true', rt.PREFIX+'MARKETING_VALID_DAYS':'0'}
        self.manifest = dict(versions={}, notice_sha256=rt.sha('notice'), effective='2026-12-13',
                             marketing_valid_days=0)
        for name, suffix in rt.POLICIES.items():
            text = name + '\n시험'
            self.consent[rt.PREFIX + suffix + '_TEXT'] = text
            self.consent[rt.PREFIX + suffix + '_VERSION'] = 'v1'
            self.manifest['versions'][name] = 'v1@' + rt.sha(text)
        self.manifest['digest'] = self.pins['policy'] = rt.fingerprint(self.manifest)

    def env(self):
        return rt.overlay(self.private, self.pins, consent=self.consent, manifest=self.manifest)

    def test_fields(self):
        env = self.env()
        self.assertEqual('OK', toss_sales_preflight.check('test', {
            key: env[key] for key in env.keys() & toss_sales_preflight.FIELDS}))
        self.assertEqual((env['SERVER_PORT'], env['MAIL_PORT']), ('18081','19125'))
        self.assertEqual(env['APP_MAIL_CAMPAIGNS_DISPATCH_ENABLED'], 'false')
        self.assertNotIn('NCP_MAIL_SECRET_KEY', env)

    def test_unsafe_or_unpinned(self):
        for field, bad in [('TOSS_CLIENT_KEY','live_ck_fixture'), ('TOSS_SECRET_KEY','test_ck_invalid'),
                           ('PAYMENT_BILLING_KEY_0_ID','other'), ('MAIL_PASSWORD','short'),
                           ('TOSS_BILLING_ISSUE_URL','override'), ('SPRING_APPLICATION_JSON','{}')]:
            with self.subTest(field=field), patch.dict(self.private,{field:bad}), \
                    patch.dict(self.pins,{field:rt.sha(bad)}), self.assertRaises(ValueError):
                self.env()
        for name in self.private:
            with patch.dict(self.pins,{name:'0'*64}), self.assertRaisesRegex(ValueError, 'PRIVATE_PIN'):
                self.env()

    def test_policy(self):
        for key in self.consent:
            with patch.dict(self.consent,{key:'other'}), self.assertRaises(ValueError):
                self.env()
        self.manifest['effective'] = '2026-12-31'
        with self.assertRaisesRegex(ValueError, 'POLICY_DIGEST'):
            self.env()

    def test_budget(self):
        levels = dict(monthlyLimit=5, recipientDailyLimit=2, minimumIntervalSeconds=7)
        expected = dict(activation='SALES_MAIL_APPROVED', recipientPolicy='application', recipientHashes=[],
                        billingNotices=True, operationalNotices=True, operatorRecipientHash=rt.sha(self.contact),
                        **levels)
        pin = rt.fingerprint(expected)
        self.assertEqual(expected, rt.relay_policy(self.contact,levels,approved_pin=pin,remaining_free=5))
        for remaining, approval in ((4,pin),(5,'f'*64)):
            with self.assertRaises(ValueError):
                rt.relay_policy(self.contact,levels,approved_pin=approval,remaining_free=remaining)

    def test_mode(self):
        contract, check = assemble.worker_contract()
        self.assertEqual(contract['B2_MODE'], rt.MODE)
        base = '/var/lib/atstudio-online-trial/' + '1'*32
        args = rt.launch_args(base+'/mailbox', base+'/continuity')
        props = check(args)
        self.assertEqual(len(props),22)
        self.assertEqual(props['app.b2.trial-ledger'],rt.LEDGER)
        self.assertNotIn('fixture',' '.join(args))
        with self.assertRaises(ValueError):
            check(args+('--app.listening.enabled=true',))
        with self.assertRaises(ValueError):
            rt.launch_args(base+'/mailbox', base+'/../continuity')

    def test_nginx(self):
        base = assemble.renderer()
        module = assemble.load(HERE/'render_with_policy_v2.py', public_routes.extend(base))
        active = nginx.fixture()
        self.assertEqual(nginx.site.PILOT_SHA, module.PILOT_SHA)
        for site in (nginx.site, module):
            with self.assertRaises(ValueError):
                site.render_candidate(active,nginx.HTTP,nginx.UPSTREAM)
        with patch.object(module,'PILOT_SHA',assemble.sha(active)):
            for inputs in ((active+b'x',nginx.HTTP,nginx.UPSTREAM),
                           (active,nginx.HTTP+b'x',nginx.UPSTREAM),(active,nginx.HTTP,nginx.UPSTREAM+b'x')):
                with self.assertRaises(ValueError):
                    module.render_candidate(*inputs)
            text = module.render_candidate(active,nginx.HTTP,nginx.UPSTREAM).decode()
        prior = nginx.site._candidate(active.decode()).decode()
        self.assertEqual(text.replace(public_routes.additions(),''),prior)
        self.assertEqual(text.count('location = /trial/'),2)
        self.assertIn('disable_symlinks on;',text)
        for route, name in public_routes.ROUTES.items():
            body = text.split(f'    location = {route} {{\n',1)[1].split('\n    }\n',1)[0]
            self.assertIn('limit_except GET { deny all; }',body)
            self.assertIn('alias '+public_routes.PUBLIC+name+';',body)
            self.assertIn('no-store',body)
            self.assertIn('Content-Security-Policy',body)
            self.assertNotRegex(body,r'proxy|rewrite|try_files')
        for bad in ('/trial/terms/','/trial/privacy.html','/trial/anything'):
            for pattern in re.findall(r'location ~ "([^"]+)"',text):
                self.assertIsNone(re.fullmatch(pattern,bad))
        with self.assertRaises(ValueError):
            public_routes.extend(base+b'\n')


if __name__ == '__main__':
    unittest.main()
