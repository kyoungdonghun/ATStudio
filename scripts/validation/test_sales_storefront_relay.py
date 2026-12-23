"""Ephemeral HTTP listener with a stubbed upstream. No JAR or browser required."""
from http.client import HTTPConnection, HTTPMessage
from io import BytesIO
from datetime import date
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
import uuid

import sales_storefront_relay as r
import sales_storefront_browser as browser

MARKER = {'X-ATStudio-App-Mode':r.MODE}
WRITE = {**MARKER, 'Origin':r.ORIGIN, 'Content-Type':'application/json'}


class StorefrontRelayTest(unittest.TestCase):
    def setUp(self):
        server = ThreadingHTTPServer((r.lab_api.HOST, 0), r.Relay)
        server.assets = {'/index.html':('text/html',b'index')}
        server.routes = r.routes()
        server.lab = SimpleNamespace(own=lambda: True)
        self.server = server
        Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        stub = patch.object(r,'HTTPConnection')
        self.upstream = stub.start()
        self.addCleanup(stub.stop)
        self.app = self.upstream.return_value
        self.reply = self.app.getresponse.return_value
        self.reply.status = 200
        self.reply.getheader.side_effect = lambda k,d=None: r.APP if k=='X-ATStudio-App-Mode' else d
        self.reply.read.return_value = b'bytes'

    def call(self, target, headers=None, method='GET', body=None):
        conn = HTTPConnection(r.lab_api.HOST, self.server.server_port, timeout=3)
        try:
            conn.request(method,target,body,{'Host':r.ADDRESS, **(headers or {})})
            res = conn.getresponse()
            self.h, self.body = res.headers, res.read()
            return res.status
        finally:
            conn.close()

    def test_pages(self):
        for p in r.edge.PAGES:
            path = r.re.sub(':[A-Za-z]+','1',p)
            self.assertEqual(self.call(path),200,path)
            self.assertEqual(self.h['X-ATStudio-Sales-Mode'],r.MODE)
            self.assertEqual(self.body,b'index')
        self.assertEqual(self.call('/unknown'),403)
        self.assertEqual(self.call('/admin',{'Host':'localhost'}),403)
        self.upstream.assert_not_called()

    def test_assets_and_version_pairing(self):
        with TemporaryDirectory() as tmp, patch.object(r.lab_api,'ROOT',Path(tmp)):
            web = Path(tmp)/'frontend/dist-sales-storefront'
            (web/'assets').mkdir(parents=True)
            (web/'index.html').write_text('<script src="/assets/entry.js"></script>')
            (web/'release-id.txt').write_text(r.ID)
            (web/'assets/base.css').write_text('body{}')
            entry = web/'assets/entry.js'
            script = f'"{r.MODE}";import "./base.css";' + json.dumps(
                r.MANIFEST.read_text(encoding='ascii').splitlines(), separators=(',',':'))
            entry.write_text(script)
            self.assertEqual(len(r.assets()),3)
            for corrupt in [script.replace('base.css','other.css'),
                            script.replace('auth/login','auth/other'),
                            script+' "https://js.tosspayments.com/"']:
                entry.write_text(corrupt)
                with self.assertRaises(ValueError):
                    r.assets()
            entry.write_text(script)
            (web/'release-id.txt').write_text(r.lab_api.RELEASE)
            with self.assertRaises(ValueError):
                r.assets()

    def test_contract(self):
        lines = r.edge.ROUTES.with_name('journey-routes.txt').read_text().splitlines()
        self.assertEqual(len(lines),129)
        for line in lines:
            self.assertIsNotNone(self.server.routes.fullmatch(r.re.sub(r'\{[A-Za-z]+\}','1',line)),line)
        for path in ('/api/tracks/1/../1/download','/api/tracks/2/download',
                     '/api/tracks/1/download?x=1','/uploads/tracks/audio/source.wav',
                     '/api/admin/storage-integrity','/api/tracks/1%2Fdownload'):
            self.assertEqual(self.call(path, MARKER),403)
        self.assertEqual(self.call('/api/tracks/1', WRITE,'DELETE'),403)
        self.upstream.assert_not_called()

    def test_auto_renewal_controls(self):
        for method,path in [('DELETE','/api/user-subscriptions/me'),
                            ('POST','/api/user-subscriptions/me/reactivate')]:
            headers = {**WRITE,'Authorization':'Bearer fixture'}
            self.upstream.reset_mock()
            self.assertEqual(self.call(path,WRITE,method),403)
            self.assertEqual(self.call(path+'?',headers,method),403)
            self.assertEqual(self.call(path+'?user=1',headers,method),403)
            self.assertEqual(self.call(path,headers,method,b'{}'),403)
            self.assertEqual(self.call(path,headers,'PUT'),403)
            self.upstream.assert_not_called()
            self.assertEqual(self.call(path,headers,method),200 if r.PRICING else 403)
            self.assertEqual(self.app.request.call_count,int(r.PRICING))

    def test_pricing_guard(self):
        path='/api/user-subscriptions/me/price-changes/1/decision'
        data=b'{"choice":"WITHDRAW","decisionVersion":32}'
        self.assertEqual(self.call(path+'?a=1',WRITE,'POST',data),403)
        self.assertEqual(self.call(path,{**WRITE,'Content-Type':'text/plain'},'POST',data),403)
        self.assertEqual(self.call(path.replace('/1/','/0/'),WRITE,'POST',data),403)
        self.assertEqual(self.call(path.replace('/1/','/01/'),WRITE,'POST',data),403)
        self.assertEqual(self.call(path,WRITE,'PUT',data),403)
        self.upstream.assert_not_called()
        self.assertEqual(self.call(path,WRITE,'POST',data),200 if r.PRICING else 403)
        if not r.PRICING:
            self.upstream.assert_not_called()
            return
        self.assertEqual(self.app.request.call_args.args[:3],('POST',path,data))
        # A stale version is rejected by the app. The relay must neither retry nor mask that denial.
        self.reply.status=400
        self.assertEqual(self.call(path,WRITE,'POST',data),400)
        self.assertEqual(self.h['X-ATStudio-Sales-Mode'],r.MODE)
        self.assertEqual(self.app.request.call_count,2)

    def test_write_guard(self):
        for headers in ({k:v for k,v in WRITE.items() if k!='Origin'},
                        {k:v for k,v in WRITE.items() if k!='X-ATStudio-App-Mode'},
                        {**WRITE,'Origin':'null'},
                        {**WRITE,'X-ATStudio-App-Mode':r.APP}):
            self.assertEqual(self.call('/api/users',headers,'POST'),403)
        self.assertEqual(self.call('/api/users/me',MARKER,body=b'x'),413)
        self.upstream.assert_not_called()
        self.assertEqual(self.call('/api/users',WRITE,'POST',b'{}'),200)

    def test_member_and_payment_writes_keep_journey_contract(self):
        for suffix in ('users','auth/login','auth/refresh','auth/logout',
                       'payments/billing-agreements/prepare','payments/billing-agreements/consent',
                       'payments/billing-agreements/confirm'):
            path = '/api/'+suffix
            self.assertEqual(self.call(path,{**WRITE,'Content-Type':'text/plain'},'POST',b'{}'),403)
            self.assertEqual(self.call(path+'?extra=1',WRITE,'POST',b'{}'),403)
            self.assertEqual(self.call(path,WRITE,'POST',b'x'*16385),413)
        self.upstream.assert_not_called()
        self.assertEqual(self.call(path,WRITE,'POST',b'x'*16384),200)
        self.assertEqual(self.app.request.call_args.args[2], b'x'*16384)
        self.assertEqual(self.call(path,{**WRITE,'Content-Type':'application/json;charset=UTF-8'},
                                   'POST',b'{}'),200)

    def test_member_rejection_drains_only_a_bounded_body(self):
        for size, status, consumed in [('16385',413,16385), ('999999999',413,32768),
                                       ('bad',413,0), ('2',403,2)]:
            handler = object.__new__(r.Relay)
            handler.command, handler.path = 'POST', '/api/users'
            handler.requestline = 'POST /api/users HTTP/1.1'
            handler.headers = HTTPMessage()
            for key,value in {**WRITE,'Host':r.ADDRESS,'Content-Length':size}.items():
                handler.headers[key] = value
            if status == 403:
                handler.headers.replace_header('Content-Type','text/plain')
            handler.connection = Mock()
            handler.rfile = BytesIO(b'x'*40000)
            handler.send_error = Mock()
            handler.do_GET()
            handler.send_error.assert_called_once_with(status)
            self.assertEqual(handler.rfile.tell(), consumed)
        self.upstream.assert_not_called()

    def test_rejection_does_not_wait_for_a_missing_body(self):
        handler = object.__new__(r.Relay)
        handler.headers = HTTPMessage()
        handler.headers['Content-Length'] = '16385'
        handler.connection = Mock()
        handler.rfile = Mock()
        handler.rfile.read1.side_effect = TimeoutError
        handler.send_error = Mock()
        handler.reject(413)
        handler.send_error.assert_called_once_with(413)
        self.assertLessEqual(handler.connection.settimeout.call_args.args[0], 0.25)
        handler.rfile.read1.assert_called_once_with(16385)
        handler.headers['Content-Length'] = '1'
        handler.reject(403)
        handler.rfile.read1.assert_called_once_with(16385)

    def test_relay_denial_distinguishable_from_app_denial(self):
        self.reply.status = 403
        path = '/api/admin/payments/orders'
        self.assertEqual(self.call(path),403)
        self.assertIsNone(self.h.get('X-ATStudio-Sales-Mode'))
        self.upstream.assert_not_called()
        self.assertEqual(self.call(path,MARKER),403)
        self.assertEqual(self.h.get('X-ATStudio-Sales-Mode'),r.MODE)
        self.app.request.assert_called_once()

    def test_empty_logout_matches_the_real_client(self):
        headers = {k:v for k,v in WRITE.items() if k!='Content-Type'}
        path = '/api/auth/logout'
        for target in ['/api/auth/login',path+'?extra=1']:
            self.assertEqual(self.call(target,headers,'POST'),403)
        self.assertEqual(self.call(path,MARKER,'POST'),403)
        self.upstream.assert_not_called()
        self.reply.status = 204
        self.reply.read.return_value = b''
        self.assertEqual(self.call(path,headers,'POST'),204)
        self.app.request.assert_called_once()

    def test_link_requires_explicit_versioned_api_call(self):
        suffix = '?token='+str(uuid.uuid4())
        api = '/api/auth/verify-email'+suffix
        page = '/email-verify'+suffix
        self.assertEqual(self.call(page),200)
        self.assertEqual(self.h['Referrer-Policy'],'no-referrer')
        self.assertEqual(self.h['Cache-Control'],'no-store')
        self.assertIn("default-src 'self'",self.h['Content-Security-Policy'])
        self.assertEqual(self.call(api),403)
        for prefix in [page,api]:
            self.assertEqual(self.call(prefix+'&token=invalid',MARKER),403)
        self.upstream.assert_not_called()
        self.assertEqual(self.call(api,MARKER),200)

    def test_audio_and_stripped_headers(self):
        self.reply.status = 206
        self.reply.getheaders.return_value = [('Content-Disposition','attachment'),
            ('Accept-Ranges','bytes'),('Content-Range','bytes 0-4/10'),
            ('Set-Cookie','ignored'),('X-Accel-Redirect','ignored')]
        self.assertEqual(self.call('/api/tracks/1/stream',{'Range':'bytes=0-4','Cookie':'ignored'}),206)
        forwarded = self.app.request.call_args.args[-1]
        self.assertEqual(forwarded,{'X-ATStudio-App-Mode':r.APP,
                         'X-ATStudio-Client-IP':r.lab_api.HOST,'Range':'bytes=0-4'})
        self.assertEqual(self.h['Content-Range'],'bytes 0-4/10')
        self.assertEqual(self.h['Content-Disposition'],'attachment')
        for k in ['Set-Cookie','X-Accel-Redirect','X-ATStudio-App-Mode']:
            self.assertNotIn(k,self.h)
        self.assertEqual(self.call('/api/tracks/1/download'),403)
        self.assertEqual(self.call('/api/tracks/1/download',MARKER),206)

    def test_lost_ownership(self):
        self.server.lab.own = lambda: False
        self.assertEqual(self.call(r.CAPS),503)
        self.upstream.assert_not_called()

    def test_abandoned_browser_request_is_not_replayed(self):
        handler = object.__new__(r.Relay)
        with patch.object(r.BaseRelay, 'handle', side_effect=ConnectionAbortedError) as dispatch:
            handler.handle()
            dispatch.assert_called_once_with()
        self.assertTrue(handler.close_connection)

    def test_release_mismatch_and_redirect(self):
        self.reply.status = 302
        self.assertEqual(self.call(r.CAPS),502)
        self.reply.status = 200
        self.reply.getheader.side_effect = lambda *args: r.MODE
        self.assertEqual(self.call(r.CAPS),502)
        self.assertIsNone(self.h.get('X-ATStudio-Sales-Mode'))


class PurchaseFixtureTest(unittest.TestCase):
    def test_due_today_requires_real_anniversary(self):
        for day,annual in [('2026-03-31',False),('2024-02-29',True),('2026-07-31',False)]:
            with self.assertRaisesRegex(RuntimeError,'calendar anniversary'):
                browser.check_anniversary(date.fromisoformat(day),annual)
        for day,annual in [('2024-03-29',False),('2026-03-31',True),('2024-02-29',False),
                           ('2026-01-31',False),('2026-12-20',True)]:
            browser.check_anniversary(date.fromisoformat(day),annual)

    def test_renewal_requires_matching_owned_prior_payment_and_delivery(self):
        with patch.object(browser,'PRICING',True), patch.object(browser,'LEGACY',False):
            for release,amount,owned in [(browser.RELEASE16,99000,True),(browser.RELEASE18,9900,True),
                                         (browser.RELEASE18,99000,False)]:
                lab=SimpleNamespace(release=release,amount=amount,own=lambda:owned,renew_once=Mock())
                sql=Mock()
                with self.assertRaises(RuntimeError):
                    browser.renew_due(sql,lab,annual=True)
                sql.assert_not_called()
                lab.renew_once.assert_not_called()
            for annual,amount in [(False,9900),(True,99000)]:
                lab=SimpleNamespace(release=browser.RELEASE18,amount=amount,own=lambda:True,renew_once=Mock())
                for result in ('0','2',''):
                    sql=Mock(return_value=result)
                    with self.assertRaisesRegex(RuntimeError,'anniversary'):
                        browser.renew_due(sql,lab,annual)
                    lab.renew_once.assert_not_called()
                snapshot=str(uuid.uuid4())
                sql=Mock(side_effect=['1',snapshot,snapshot])
                self.assertEqual(browser.renew_due(sql,lab,annual),snapshot)
                lab.renew_once.assert_called_once_with()
                age=sql.call_args_list[0].args[0]
                for constraint in ("DATABASE()='ats11b_sales'","release_id='ats-local-18-20261220'",
                                   "u.email='buyer@example.invalid'","BINARY server_uuid=@@server_uuid",
                                   "o.status='DONE'","@e=@today","DATE(l.recorded_at)=@today"):
                    self.assertIn(constraint,age)
                self.assertNotIn('INSERT',age)

    def test_retry_timeline_pins_single_synthetic_approval_and_maintains_original_end(self):
        for annual,amount,interval in [(False,9900,'MONTH'),(True,99000,'YEAR')]:
            lab=SimpleNamespace(release=browser.FIXTURE,amount=amount,own=lambda:True)
            sql=Mock(side_effect=['0','1','1\t2026-12-19'])
            if not r.PRICING:
                for fixture in (browser.retry_offer_fixture,browser.retry_fixture):
                    with self.assertRaises(RuntimeError):
                        fixture(sql,lab,annual=annual)
                sql.assert_not_called()
                continue
            browser.retry_offer_fixture(sql,lab,annual=annual)
            self.assertEqual(browser.retry_fixture(sql,lab,annual=annual),'2026-12-19')
            offer, timeline=[item.args[0] for item in sql.call_args_list[1:]]
            for statement in (offer,timeline):
                self.assertIn("DATABASE()='ats11b_sales'",statement)
                self.assertIn("release_id='ats-local-18-20261220'",statement)
                self.assertIn("u.email='buyer@example.invalid'",statement)
                self.assertIn('BINARY server_uuid=@@server_uuid',statement)
                self.assertIn('NOT EXISTS (SELECT 1 FROM sales_license_period)',statement)
            self.assertIn("d.choice='ACCEPT'",timeline)
            self.assertIn("m.event_key=CONCAT('price-decision-',d.id)",timeline)
            self.assertIn(f'SET @e=DATE_ADD(@s,INTERVAL 1 {interval})',timeline)
            self.assertIn('next_billing_at=@e,renewal_retry_at=@today',timeline)
            self.assertIn('expires_at=@e WHERE id=@sid AND user_id=@uid',timeline)
            self.assertTrue(all('WHERE ' in block for block in timeline.split(';') if block.strip().startswith('UPDATE ')))

    def test_retry_fixture_denies_unowned_target_and_missing_or_duplicate_matches(self):
        with patch.object(browser,'PRICING',True), patch.object(browser,'LEGACY',False):
            for release,amount,owned in [(browser.RELEASE16,99000,True),(browser.RELEASE18,9900,True),
                                         (browser.RELEASE18,99000,False)]:
                lab=SimpleNamespace(release=release,amount=amount,own=lambda:owned)
                sql=Mock()
                for fixture in (browser.retry_offer_fixture,browser.retry_fixture):
                    with self.assertRaises(RuntimeError):
                        fixture(sql,lab,annual=True)
                sql.assert_not_called()
            lab=SimpleNamespace(release=browser.RELEASE18,amount=99000,own=lambda:True)
            for result in ('','0\t2026-12-19','2\t2026-12-19','1\tNULL'):
                with self.assertRaises(RuntimeError):
                    browser.retry_fixture(Mock(return_value=result),lab,annual=True)
            for results in (['1'],['0','0'],['0','2']):
                with self.assertRaises(RuntimeError):
                    browser.retry_offer_fixture(Mock(side_effect=results),lab,annual=True)

    def test_successive_prices_only_seed_prior_approval_on_owned_stage18_delivery(self):
        for annual,amount,prior,new in [(False,9900,11900,13900),(True,99000,119000,139000)]:
            lab=SimpleNamespace(release=browser.FIXTURE, amount=amount, own=lambda:True)
            sql=Mock(side_effect=['0','1','1'])
            if not r.PRICING:
                with self.assertRaises(RuntimeError):
                    browser.next_version_fixture(sql,lab,annual=annual)
                sql.assert_not_called()
                continue
            browser.next_version_fixture(sql,lab,annual=annual)
            first, second=[item.args[0] for item in sql.call_args_list[1:]]
            for insert in (first,second):
                self.assertIn('JOIN sales_license_period',insert)
                self.assertIn(f'p.amount={amount} AND c.previous_amount=p.amount AND c.new_amount={prior}',insert)
                self.assertIn("release_id='ats-local-18-20261220'",insert)
                self.assertIn('BINARY server_uuid=@@server_uuid',insert)
            self.assertIn("c.id,u.id,'ACCEPT',c.effective_on - INTERVAL 1 DAY",first)
            self.assertIn(f'c.new_amount,{new},c.effective_on + INTERVAL 1 DAY',second)

    def test_successive_prices_reject_wrong_owner_release_or_effect(self):
        with patch.object(browser,'PRICING',True), patch.object(browser,'LEGACY',False):
            for release,amount,owned in [(browser.RELEASE16,99000,True),(browser.RELEASE18,9900,True),
                                         (browser.RELEASE18,99000,False)]:
                lab=SimpleNamespace(release=release,amount=amount,own=lambda:owned)
                sql=Mock()
                with self.assertRaises(RuntimeError):
                    browser.next_version_fixture(sql,lab,annual=True)
                sql.assert_not_called()
            lab=SimpleNamespace(release=browser.RELEASE18,amount=99000,own=lambda:True)
            for responses in [['1'],['0','0'],['0','2'],['0','1','0'],['0','1','2']]:
                sql=Mock(side_effect=responses)
                with self.assertRaises(RuntimeError):
                    browser.next_version_fixture(sql,lab,annual=True)
                self.assertEqual(sql.call_count,len(responses))
            lab.own=Mock(side_effect=[True,False])
            sql=Mock(side_effect=['0','1'])
            with self.assertRaises(RuntimeError):
                browser.next_version_fixture(sql,lab,annual=True)
            self.assertEqual(sql.call_count,2)

    def test_future_price_fixture_is_opt_in_and_release_bound(self):
        for annual,amount in [(False,9900),(True,99000)]:
            lab = SimpleNamespace(release=browser.FIXTURE, amount=amount, own=lambda:True)
            sql = Mock(side_effect=['0','1','1'])
            if not r.PRICING:
                with self.assertRaises(RuntimeError):
                    browser.version_fixture(sql,lab,annual=annual,tomorrow=True)
                sql.assert_not_called()
                continue
            browser.version_fixture(sql,lab,annual=annual,tomorrow=True)
            insert = sql.call_args_list[1].args[0]
            self.assertIn('DATE(UTC_TIMESTAMP()+INTERVAL 9 HOUR) + INTERVAL 1 DAY', insert)
            self.assertIn("release_id='ats-local-18-20261220'",insert)
            lab.release = r.lab_api.RELEASE16
            with self.assertRaises(RuntimeError):
                browser.version_fixture(sql,lab,annual=annual,tomorrow=True)
            self.assertEqual(sql.call_count,3)


    def test_version_event_requires_delivered_cycle_and_preserves_base_price(self):
        with patch.object(browser, 'LEGACY', False):
            for annual, cycle, paid, changed in [(True,'YEARLY',99000,119000),(False,'MONTHLY',9900,11900)]:
                lab = SimpleNamespace(release=browser.FIXTURE, amount=paid, own=lambda:True)
                sql = Mock(side_effect=['0','1','1'])
                browser.version_fixture(sql,lab,annual=annual)
                insert = sql.call_args_list[1].args[0]
                self.assertIn('INSERT INTO subscription_price_changes',insert)
                self.assertIn('JOIN sales_license_period',insert)
                self.assertIn(f"r.amount={paid} AND r.billing_cycle='{cycle}'",insert)
                self.assertIn(f'r.amount, {changed}, DATE(UTC_TIMESTAMP()+INTERVAL 9 HOUR)',insert)
                self.assertIn('BINARY server_uuid=@@server_uuid',insert)
                self.assertIn('s.price_monthly=9900 AND s.price_yearly=99000',sql.call_args.args[0])

    def test_price_event_and_cancel_require_owner_and_matching_release_amount(self):
        for legacy, release, amount, owned in [
                (True,browser.FIXTURE,99000,True),(False,r.lab_api.RELEASE,99000,True),
                (False,browser.FIXTURE,9900,True),(False,browser.FIXTURE,99000,False)]:
            with self.subTest(legacy=legacy, release=release, amount=amount, owned=owned), \
                    patch.object(browser,'LEGACY',legacy):
                lab = SimpleNamespace(release=release, amount=amount, own=lambda:owned)
                sql = Mock()
                with self.assertRaises(RuntimeError):
                    browser.version_fixture(sql,lab,annual=True)
                with self.assertRaises(RuntimeError):
                    browser.cancelled_fixture(sql,lab)
                sql.assert_not_called()

    def test_version_rejects_prior_event_or_bad_insert_count(self):
        lab = SimpleNamespace(release=browser.FIXTURE, amount=99000, own=lambda:True)
        with patch.object(browser,'LEGACY',False):
            for responses in [['1'],['0','0'],['0','2']]:
                sql = Mock(side_effect=responses)
                with self.assertRaises(RuntimeError):
                    browser.version_fixture(sql,lab,annual=True)
                self.assertEqual(sql.call_count,len(responses))

    def test_cancel_stops_renewal_only_for_one_issued_annual_term(self):
        lab = SimpleNamespace(release=browser.FIXTURE, amount=99000, own=lambda:True)
        with patch.object(browser,'LEGACY',False):
            for count in ('0','1','3'):
                with self.assertRaises(RuntimeError):
                    browser.cancelled_fixture(Mock(return_value=count),lab)
            sql = Mock(return_value='2')
            browser.cancelled_fixture(sql,lab)
            update = sql.call_args.args[0]
            self.assertIn('BINARY server_uuid=@@server_uuid',update)
            self.assertIn('JOIN sales_license_period',update)
            self.assertIn("s.status='CANCELLED', b.status='CANCELLED'",update)
            self.assertIn('s.expires_at=r.ends_on',update)
            self.assertNotIn('expires_at',update.split('SET ')[1].split('WHERE ')[0])

    def test_snapshot_requires_a_v4_license(self):
        row = str(uuid.uuid4())+' 01 02'
        self.assertEqual(browser.delivery_snapshot(Mock(return_value=row)),row)
        with self.assertRaises(AssertionError):
            browser.delivery_snapshot(Mock(return_value=str(uuid.UUID(int=0))))

    def test_member_reprice_targets_only_selected_paid_cycle(self):
        for cycle, amount in [('YEARLY',99000),('MONTHLY',9900)]:
            with self.subTest(cycle=cycle), patch.object(browser,'LEGACY',False):
                lab = SimpleNamespace(release=browser.FIXTURE, amount=amount, own=lambda:True)
                sql = Mock(side_effect=['1','1'])
                browser.reprice_fixture(sql, lab, member_cycle=cycle)
                command = sql.call_args_list[0].args[0]
                self.assertIn(f"r.amount={amount} AND r.billing_cycle='{cycle}'",command)
                self.assertIn('price_monthly=12900,price_yearly=129000',command)
                self.assertIn('BINARY server_uuid=@@server_uuid',command)

    def test_member_reprice_rejects_wrong_cycle_or_unowned_state(self):
        for legacy, release, amount, owned in [
                (True,browser.FIXTURE,9900,True),(False,r.lab_api.RELEASE,9900,True),
                (False,browser.FIXTURE,99000,True),(False,browser.FIXTURE,9900,False)]:
            with patch.object(browser,'LEGACY',legacy):
                lab = SimpleNamespace(release=release, amount=amount, own=lambda:owned)
                sql = Mock()
                with self.assertRaises(RuntimeError):
                    browser.reprice_fixture(sql,lab,member_cycle='MONTHLY')
                with self.assertRaises(ValueError):
                    browser.reprice_fixture(sql,lab,member_cycle='UNKNOWN')
                sql.assert_not_called()

    def test_price_change_requires_the_owned_annual_fixture(self):
        for legacy, release, amount, owned in [
                (True, browser.FIXTURE, 99000, True),
                (False, r.lab_api.RELEASE, 99000, True),
                (False, browser.FIXTURE, 9900, True),
                (False, browser.FIXTURE, 99000, False)]:
            with self.subTest(legacy=legacy, release=release, amount=amount, owned=owned), \
                    patch.object(browser, 'LEGACY', legacy):
                sql = Mock()
                lab = SimpleNamespace(release=release, amount=amount, own=lambda:owned)
                with self.assertRaisesRegex(RuntimeError, 'Owned stage 16 annual fixture'):
                    browser.reprice_fixture(sql, lab)
                sql.assert_not_called()

    def test_missing_or_multiple_price_updates_abort(self):
        with patch.object(browser, 'LEGACY', False):
            lab = SimpleNamespace(release=browser.FIXTURE, amount=99000, own=lambda:True)
            for changed in ('0','2'):
                sql = Mock(return_value=changed)
                with self.assertRaises(AssertionError):
                    browser.reprice_fixture(sql, lab)
                self.assertEqual(sql.call_count,1)

    def test_wrong_app_cannot_start_relay(self):
        other = browser.FIXTURE if r.LEGACY else r.lab_api.RELEASE
        with self.assertRaises(RuntimeError), patch.object(r,'ThreadingHTTPServer') as startup:
            with r.relay(SimpleNamespace(own=lambda:True, release=other)):
                self.fail("unpaired release accepted")
        startup.assert_not_called()

    def test_monthly_legacy_rejects_annual_launch(self):
        with self.assertRaisesRegex(ValueError,'stage 16'):
            with r.lab_api.journey(annual=True):
                self.fail("unexpected launch")

    def test_billing_only_accepts_the_selected_cycle(self):
        for annual, valid, wrong in [(True,99000,9900),(False,9900,99000)]:
            with self.subTest(annual=annual), ThreadingHTTPServer((r.lab_api.HOST,0),r.lab_api.Billing) as server:
                lab = server.lab = r.lab_api.Lab(annual=annual)
                lab.customer = 'local'
                auth = r.lab_api.base64.b64encode(b'test_sk_local_inert:').decode()
                headers = {'Authorization':'Basic '+auth, 'Content-Type':'application/json',
                           'Idempotency-Key':'local'}
                Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()
                try:
                    for amount, expected in [(wrong,400),(valid,200)]:
                        conn = HTTPConnection(r.lab_api.HOST,server.server_port,timeout=3)
                        try:
                            payload = dict(customerKey='local',amount=amount,orderId='local',orderName='local',
                                           customerEmail=r.lab_api.BUYER)
                            conn.request('POST','/charge/local-billing-14',json.dumps(payload),headers)
                            response=conn.getresponse()
                            self.assertEqual(response.status,expected)
                            if expected==200:
                                self.assertEqual(json.loads(response.read())['totalAmount'],valid)
                        finally:
                            conn.close()
                    self.assertEqual((lab.requests,lab.accepted,lab.charges),(2,1,1))
                finally:
                    server.shutdown()


if __name__ == '__main__':
    unittest.main()
