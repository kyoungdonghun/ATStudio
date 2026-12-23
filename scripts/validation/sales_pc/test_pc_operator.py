"""Synthetic inputs only. The opt-in integration never calls the operator launcher or mail path."""
from contextlib import contextmanager, nullcontext, redirect_stdout
from datetime import datetime, timedelta, timezone
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase, skipUnless
from unittest.mock import patch

from scripts.validation.sales_pc import pc_operator as op, pc_database as db


class SyntheticRoot(TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory(prefix='ats-pc15-check-'))).resolve()
        self.enterContext(patch.object(op, 'private_root', return_value=self.root))
        self.state = op.run_state()
        self.review = self.root/'reviewed.sha256'
        self.enterContext(patch.object(op, 'REVIEW', self.review))


class OperatorTest(SyntheticRoot):
    def test_tty_and_independent_review_precede_private_inputs(self):
        with patch.object(op,'contacts') as contacts, patch.object(op,'modules') as modules:
            with patch.object(op.sys.stdin,'isatty',return_value=False), self.assertRaises(RuntimeError):
                op.run()
            with patch.object(op,'tty'):
                with self.assertRaises(FileNotFoundError):
                    op.run()
                self.review.write_text('1'*64)
                with patch.object(op,'fingerprint',return_value='2'*64), self.assertRaises(RuntimeError):
                    op.run()
            contacts.assert_not_called()
            modules.assert_not_called()
        self.assertFalse(self.state.exists())

    def test_review_changes_on_one_byte(self):
        with patch.object(op,'ROOT',self.root), patch.object(op,'FILES',[op.ARCHIVE, 'edge.py']), \
                patch.object(op,'JAR',op.digest('synthetic')):
            jar = self.root/op.ARCHIVE
            jar.parent.mkdir(parents=True)
            jar.write_bytes(b'synthetic')
            edge = self.root/'edge.py'
            edge.write_bytes(b'abc')
            self.review.write_text(op.fingerprint())
            op.reviewed()
            edge.write_bytes(b'abC')
            with self.assertRaises(RuntimeError):
                op.reviewed()

    def test_hidden_pair_and_historic_references_are_independent(self):
        pins = self.root/'routing-pins'
        pins.mkdir()
        config = dict(MaximumTrialDeliveries=6, MaximumIncrementalCostKrw=0, TrialRecipient='offline@example.invalid',
                      ServiceId='synthetic',OperatorMailbox='contact@example.invalid')
        client, secret = 'test_ck_fixtureA', 'test_sk_fixtureB'
        for role, value in [('recipient','offline.fixture@gmail.com'),('service','synthetic'),
                            ('contact',config['OperatorMailbox']),('toss-test-client',client),
                            ('toss-test-secret',secret)]:
            (pins/(role+'.sha256')).write_text(op.digest(value))
        path = self.root/'billing-mail-wi009-routing.json'
        path.write_text(json.dumps(config))
        with self.assertRaises(RuntimeError):
            op.contacts(self.root)
        config['TrialRecipient']='offline.fixture@gmail.com'
        path.write_text(json.dumps(config))
        self.assertEqual(op.contacts(self.root),('offline.fixture@gmail.com','synthetic'))
        for key in ('live_ck_fixture', 'test_ck_wrong', 'test_ck_offline_stub'):
            with patch.object(op.getpass,'getpass',return_value=key), self.assertRaises(RuntimeError):
                op.merchant(self.root)
        with patch.object(op.getpass,'getpass',side_effect=[client,'test_sk_wrong']), self.assertRaises(RuntimeError):
            op.merchant(self.root)
        with redirect_stdout(StringIO()) as captured, patch.object(op.getpass,'getpass',side_effect=[client,secret]):
            self.assertEqual(op.merchant(self.root)['ATS_PC_CLIENT_SHA256'],op.digest(client))
        self.assertFalse(captured.getvalue())
        self.assertFalse(self.state.exists())
        self.assertEqual(set(self.root.iterdir()), {pins,path})

    def test_owner_only_reservation_is_exclusive_and_durable(self):
        self.assertEqual(op.status(self.state),'UNUSED')
        op.reserve(self.state, db)
        db.owner(self.state)
        self.assertEqual(op.status(self.state),'CONSUMED_REVIEW_REQUIRED')
        with self.assertRaises(RuntimeError):
            op.reserve(self.state,db)
        db.write(self.state/'complete',b'1')
        self.assertEqual(op.status(self.state),'MATCHED_LOCAL_CLEANUP_COMPLETE')
        with self.assertRaises(RuntimeError):
            op.reserve(self.state,db)

    def test_any_missing_comparison_retains_the_claim(self):
        self.state.mkdir()
        db.write(self.state/'consumed', b'1')
        mail = self.state/'mail'
        mail.mkdir()
        order = 'ATS-BILL-20261220-AABBCCDD'
        mod = SimpleNamespace(app=SimpleNamespace(verify_ledger=lambda *_:order))
        def compare(received):
            op.compare_receipt(mod,self.state,'offline',dict(sql=None),received)
        for bad in ('',order[:-1]+'1'):
            with self.assertRaises(RuntimeError):
                compare(bad)
        for item in ('verification.claim','verification.accepted','receipt.claim','receipt.accepted'):
            with self.assertRaises(FileNotFoundError):
                compare(order)
            db.write(mail/item,b'1')
        with patch('builtins.input',return_value='STOP'), self.assertRaises(RuntimeError):
            compare(order)
        self.assertFalse((self.state/'matched').exists())
        self.assertEqual(op.status(self.state),'CONSUMED_REVIEW_REQUIRED')

    def test_hidden_receipt_times_out_without_echo_or_late_input(self):
        kst = timezone(timedelta(hours=9))
        today = datetime.now(kst).date().isoformat()
        order = 'ATS-BILL-20261220-CAFEBABE'
        chars = iter(order+'\r')
        console = SimpleNamespace(kbhit=lambda:True,getwch=lambda:next(chars))
        with patch.dict(sys.modules,msvcrt=console), redirect_stdout(StringIO()) as output:
            with self.assertRaises(RuntimeError):
                op.instructions(kst,'1999-01-01')
            self.assertEqual(op.instructions(kst,today),order)
            with patch.object(op.time,'monotonic',side_effect=[0,1801]), self.assertRaises(TimeoutError):
                op.instructions(kst,today)
        self.assertNotIn(order,output.getvalue())

    def test_unknown_outcome_does_not_enter_cleanup(self):
        self.state.mkdir()
        db.write(self.state/'consumed',b'1')
        @contextmanager
        def retained(path):
            path.mkdir()
            try:
                yield dict(sql=None)
            finally:
                db.write(path/'closed',b'1')
        mod = SimpleNamespace(db=SimpleNamespace(trial_database=retained,cleanup_database=self.fail),
                              app=SimpleNamespace(_listeners=lambda _port:[]),
                              mail=SimpleNamespace(operator_mail=lambda **_:nullcontext('fake'), KST=None))
        child = SimpleNamespace(poll=lambda:None,pid=123)
        with patch.object(op,'owns',return_value=True), patch.object(op,'gateway',return_value=nullcontext()), \
                patch.object(op,'application',return_value=nullcontext(child)), \
                patch.object(op,'instructions',side_effect=TimeoutError()), self.assertRaises(TimeoutError):
            op.trial(mod,self.state,None,'offline','offline',dict(ATS_PC_CLIENT_SHA256='offline'),'offline',0)
        self.assertTrue((self.state/'database'/'closed').exists())
        self.assertEqual(op.status(self.state),'CONSUMED_REVIEW_REQUIRED')
        self.assertFalse((self.state/'matched').exists())

    def test_containment_in_dedicated_process(self):
        cmd = 'import runpy; runpy.run_path("scripts/validation/sales_pc/pc_operator.py")["supervise_children"]()'
        result = subprocess.run([sys.executable,'-I','-B','-c',cmd],cwd=op.ROOT,capture_output=True,timeout=10)
        self.assertEqual(result.returncode,0)

    def test_operator_launch_has_private_tmp_and_no_command_line_secrets(self):
        self.state.mkdir()
        db_path=self.state/'database'
        db_path.mkdir()
        jar = self.root/'fixture.jar'
        jar.write_bytes(b'local')
        holder = {}
        class Child:
            pid = 99
            stopped = False
            def __enter__(self): return self
            def __exit__(self,*_): pass
            def poll(self): return 0 if self.stopped else None
            def terminate(self): self.stopped=True
            def wait(self,_): pass
        def fake(command,**kwargs):
            holder.update(command=[str(arg) for arg in command], env=dict(kwargs['env']))
            self.assertEqual(kwargs['stdout'],subprocess.DEVNULL)
            self.assertEqual(kwargs['stderr'],subprocess.DEVNULL)
            return Child()
        app=SimpleNamespace(JDK=self.root,_listeners=lambda _:[], db_env=lambda _:dict(ATS_11B_PORT='1'))
        with patch.object(op,'JAR',op.digest('local')), patch.object(op,'owns',return_value=True), \
                patch.object(op.subprocess,'Popen',side_effect=fake), \
                op.application(app,{},'hidden','offline',dict(ATS_PC_SECRET_KEY='private'),jar,db_path,'2026-12-20') as child:
            self.assertIsNone(child.poll())
        self.assertTrue(child.stopped)
        self.assertIn('-Djava.io.tmpdir='+str(db_path),holder['command'])
        self.assertEqual(holder['command'][-1],'--pc-test')
        self.assertTrue(all('private' not in arg and 'hidden' not in arg for arg in holder['command']))
        self.assertNotIn('JAVA_TOOL_OPTIONS',holder['env'])
        self.assertEqual(holder['env']['ATS_PC_SMTP_PASSWORD'],'hidden')
        self.assertEqual(holder['env']['ATS_PC_USAGE_DATE'],'2026-12-20')


@skipUnless(os.environ.get('ATS_PC15_LOCAL_SYNTHETIC') == '1','dedicated offline fixture')
class RetainedTrialTest(SyntheticRoot):
    def test_retained_mysql_and_browser(self):
        from scripts.validation.sales_pc import rehearse as app, pc_mail as mail, edge
        from scripts.validation.sales_pc.test_pc_review import offline_archive
        jar, offline_digest = offline_archive(self)
        mod = SimpleNamespace(db=db,app=app,edge=edge,mail=mail)
        self.enterContext(patch.object(db,'location',return_value=self.state/'database'))
        op.reserve(self.state,db)
        inbox = app.Inbox()
        logfile = []
        self.assertFalse(any(app._listeners(p) for p in op.PORTS))

        def fake_mail(**kwargs):
            self.assertEqual(kwargs['jar_sha256'],offline_digest)
            return mail.offline_mail(gmail=app.GMAIL,state=self.state/'mail',sql=kwargs['sql'],capture=inbox.capture)

        @contextmanager
        def fake_application(_app,fx,secret,*_):
            with app.synthetic(fx,secret) as log:
                logfile.append(log)
                pid = int(app._listeners(19412)[0][1])
                yield SimpleNamespace(pid=pid,poll=lambda:None)

        def fake_operator(*_):
            app._browser(inbox)
            markers=logfile[0].read_bytes().splitlines()
            self.assertTrue(markers.count(b'WI141_ISSUE') == markers.count(b'WI141_CHARGE')
                            == markers.count(b'ATS_PC_RECEIPT_ACCEPTED') == 1 and b'WI141_REFUSED' not in markers)
            return inbox.order

        with patch.object(op,'JAR',offline_digest), \
                patch.object(mail,'operator_mail',side_effect=fake_mail), \
                patch.object(op,'application',side_effect=fake_application), \
                patch.object(op,'instructions',side_effect=fake_operator), \
                patch('builtins.input',return_value='MATCHED 2'), redirect_stdout(StringIO()):
            op.trial(mod,self.state,jar,app.GMAIL,'offline',dict(ATS_PC_CLIENT_SHA256=edge.OFFLINE),'offline',0)
        self.assertFalse(any(app._listeners(p) for p in op.PORTS))
        self.assertFalse((self.state/'database').exists())
        self.assertEqual(op.status(self.state),'MATCHED_LOCAL_CLEANUP_COMPLETE')
        self.assertEqual({p.name for p in self.state.iterdir()},{'consumed','mail','matched','complete'})
        with self.assertRaises(RuntimeError):
            op.reserve(self.state,db)
