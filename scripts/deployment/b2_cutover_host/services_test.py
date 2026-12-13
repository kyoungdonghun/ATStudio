"""Synthetic WI067 service state machine. No system command, credential or host path access."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
BUILDER=HERE.parent/'b2_release_check'
sys.path[:0]=[str(HERE),str(BUILDER),str(HERE.parent)]
import test_b2_nginx as nginx
import services as s
import services_render as r
import test_launch_052
from services_linux import drop


class Model:
    def __init__(self):
        self.files={s.SYSTEM+s.APP:b'old',s.SYSTEM+s.MAIL:b'stock',s.SECRET:b'cipher',
                    s.MAIL_CONF+'/smtp-auth':b'm'*43,s.HTTP:nginx.HTTP,s.PROXY:nginx.UPSTREAM,
                    s.SITE:nginx.fixture()}
        self.running=set(s.ORDER)|{s.OPERATOR,s.DB}
        self.ids={}
        self.events=[]
        self.dirs=set()
        self.taken=set()
        self.restart=False
        self.conflict=None
        self.reject=False

    def read(self,path,*a):
        return self.files[path]

    def absent(self,path):
        r.need(path not in self.files and path not in self.dirs,'EXISTS')

    def new(self,path,data,*a,**kw):
        self.absent(path)
        self.files[path]=data

    def newdir(self,path,*a,**kw):
        self.absent(path)
        self.dirs.add(path)

    appdir=newdir

    def identity(self,path,*a):
        return self.ids.setdefault(path,[3,len(self.ids)+1])

    def states(self):
        result={}
        for unit in (*s.ORDER,s.TRIAL,s.DB,s.OPERATOR):
            is_active=unit in self.running
            guarded=drop(unit,s.GUARD) in self.files if unit in s.ORDER else False
            drops=[drop(unit,k) for k in (s.NG_DROPS if unit==s.NGINX else ())]
            drops.extend(path for path in self.files if path.startswith(s.SYSTEM+unit+'.d/') and path.endswith('.conf'))
            result[unit]=dict(ActiveState='active' if is_active else 'inactive',
                MainPID=5 if is_active else 0,FragmentPath=s.SYSTEM+unit,InvocationID='1'*32 if is_active else '',
                RefuseManualStart='yes' if guarded else 'no',Restart='no' if not self.restart else 'always',
                DropInPaths=' '.join(sorted(drops)),UnitFileState='disabled' if unit==s.TRIAL else 'enabled')
        return result

    def live(self,unit,state):
        r.need(unit in self.running,'UNIT_DOWN')
        return state['MainPID']

    def idle(self,unit,state):
        r.need(unit not in self.running,'UNIT_RUNNING')

    def ports(self):
        return {13306,13316}.union(*(v for k,v in s.PORTS.items() if k in self.running),
                                   () if self.conflict is None else (self.conflict,))

    def put_drop(self,unit,name,data):
        self.new(drop(unit,name),data)

    def retire_drop(self,unit,name,data):
        path=drop(unit,name)
        r.need(self.files[path]==data)
        self.files[path+'.wi067-retired']=self.files.pop(path)

    def exchange(self,path,old,new):
        other=path+'.wi067-offline'
        r.need(r.sha(self.files[path])==old and r.sha(self.files[other])==new)
        self.files[path],self.files[other]=self.files[other],self.files[path]

    def stamp(self,event):
        r.need(event not in self.taken)
        self.events.append(event)
        self.taken.add(event)

    def action(self,event,unit=None):
        self.events.append((event,unit))
        r.need(event!='check' or not self.reject,'SYNTAX')
        if event=='start':
            r.need(unit in s.ORDER and drop(unit,s.GUARD) not in self.files)
            self.running.add(unit)
        elif event=='stop':
            r.need(unit in s.ORDER and drop(unit,s.GUARD) in self.files)
            self.running.remove(unit)


class Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case=test_launch_052.Entry()
        cls.case.setUp()
        cls.date=s.datetime.now(s.KST).date().isoformat()
        cls.bundle=HERE.parents[2]/'build/WI-20261213-ATS-046'
        renderer=cls.bundle/'render_with_policy_v2.py'
        cls.nginx=r.module(renderer,r.trusted(renderer,r.PINS[renderer.name]))
        cls.nginx.PILOT_SHA=r.sha(nginx.fixture())
        cls.site=cls.nginx.render_candidate(nginx.fixture(),nginx.HTTP,nginx.UPSTREAM)
        cls.prev='/var/lib/atstudio-online-trial/'+'b'*32+'/mailbox'

    def setUp(self):
        self.model=Model()
        self.probes=[]
        self.open=False
        self.owner=True
        self.mismatch=None
        src=self.case.ctx
        self.db={k:self.case.env[k] for k in r.LOGIN}
        self.db_pins={k:src['database'][k] for k in self.db}
        self.private={k:self.case.env[k] for k in (set(src['pins'])-r.TOSS-{'policy'})|{'JWT_SECRET'}}
        docs={k:(k+self.date).encode() for k in ('privacy.html','terms.html')}
        manifest={k:v for k,v in src['manifest'].items() if k!='digest'}
        manifest['effective']=self.date
        manifest['digest']=r.sha(json.dumps(manifest,sort_keys=True,separators=(',',':')).encode())
        a=dict(previous=self.prev,bridge=src['bridge'],bundle=self.bundle,builder=BUILDER,consent=src['consent'],
               manifest=manifest,pins=src['pins']|dict(policy=manifest['digest']),service_sha256='d'*64,
               policy_docs=docs,policy_pins={k:r.sha(v) for k,v in docs.items()},nginx_sha256=r.sha(self.site),
               encrypted_sha256=r.sha(b'cipher'))
        self.enterContext(patch.object(s,'Linux',return_value=self.model))
        self.enterContext(patch.object(s,'OLD_UNIT',r.sha(b'old')))
        self.enterContext(patch.object(s,'OLD_MAIL',r.sha(b'stock')))
        self.enterContext(patch.object(r,'NGINX_SHA',r.sha(self.site)))
        def probe(key):
            self.probes.append(key)
            return key!=self.mismatch
        self.runbook=s.Services(None,a,authority=lambda:self.owner,approved_open=lambda:self.open,health=probe)
        self.runbook.r.nginx.PILOT_SHA=self.nginx.PILOT_SHA
        self.assertEqual(len(self.runbook.r.web),153)

    def fence(self):
        self.runbook.stage()
        self.assertIn(s.APP,self.model.running)
        self.assertTrue(self.runbook.stop_b1())
        self.assertTrue(self.runbook.fast_fence())
        self.assertEqual(self.model.running,{s.OPERATOR,s.DB})
        self.model.files[s.LEDGER]=s.HEADER+b'PILOT:'+b'a'*64+b' '+b'b'*64+b'\n'

    def prepare(self):
        self.fence()
        self.assertTrue(self.runbook.stage_activation(self.db,self.db_pins,self.private))

    def test_activated(self):
        self.prepare()
        vals=self.model.files
        env=vals[s.CONFIG+'/non-toss.env']
        self.assertNotIn(b'TOSS',env)
        self.assertNotIn(b'B1_CANARY',env)
        ctx=json.loads(vals[s.CONFIG+'/approval.json'])
        ctx.pop('storage')
        argv,child=self.runbook.launcher.configuration(self.case.env,ctx,self.case.raw,
            self.runbook.r.runtime,self.runbook.r.policy,r.APP)
        self.assertEqual(child['MAIL_PORT'],'19125')
        self.assertEqual(child['SERVER_PORT'],'18081')
        self.assertTrue(child['TOSS_SECRET_KEY'].startswith('test_sk_'))
        self.assertEqual(json.loads(vals[s.MAIL_CONF+'/sales-policy.json'])['monthlyLimit'],500)
        self.assertEqual(vals[s.SITE],self.site)
        self.assertIn(b'/trial/terms',self.site)
        self.assertNotIn(b'--app.payment.toss',vals[s.SYSTEM+s.APP])
        self.assertIn(b'atstudio-b2-db.service',vals[s.SYSTEM+s.APP])
        self.open=True
        self.assertTrue(self.runbook.activate())
        self.assertEqual(self.probes,['sender','app','nginx'])
        self.assertEqual(self.model.running,set(s.ORDER)|{s.DB,s.OPERATOR})
        with self.assertRaises(r.Hold):
            self.runbook.resume_b1(lambda:True)

    def test_recovery(self):
        self.prepare()
        with self.assertRaises(r.Hold):
            self.runbook.resume_b1(lambda:False)
        self.assertTrue(self.runbook.resume_b1(lambda:True))
        self.assertEqual(self.model.files[s.SITE],nginx.fixture())
        self.assertEqual(self.model.files[s.SYSTEM+s.APP],b'old')
        self.assertEqual(self.probes,['previous-sender','previous-app','previous-nginx'])
        self.assertFalse(any('.service.d/' in n and n.endswith('.conf') for n in self.model.files))

    def test_recovery_syntax(self):
        self.fence()
        self.model.reject=True
        with self.assertRaisesRegex(r.Hold,'SYNTAX'):
            self.runbook.stage_activation(self.db,self.db_pins,self.private)
        self.assertEqual(self.model.running,{s.OPERATOR,s.DB})
        with self.assertRaisesRegex(r.Hold,'ORDER'):
            self.runbook.activate()
        self.model.reject=False
        self.assertTrue(self.runbook.resume_b1(lambda:True))
        self.assertEqual(self.model.files[s.SITE],nginx.fixture())

    def test_guard(self):
        self.fence()
        self.model.restart=True
        with self.assertRaisesRegex(r.Hold,'RESTART'):
            self.runbook.fenced()
        self.model.restart=False
        for self.model.conflict in [18081,19125,443,80]:
            with self.assertRaisesRegex(r.Hold,'STILL_BOUND'):
                self.runbook.fenced()
        self.model.conflict=None
        self.model.running.add(s.TRIAL)
        with self.assertRaisesRegex(r.Hold,'UNIT_RUNNING'):
            self.runbook.fenced()
        self.model.running.remove(s.TRIAL)
        self.owner=False
        with self.assertRaisesRegex(r.Hold,'OWNER'):
            self.runbook.fast_fence()

    def test_tamper(self):
        self.fence()
        with self.assertRaisesRegex(r.Hold,'NON_TOSS'):
            self.runbook.stage_activation(self.db,self.db_pins,self.private|{'TOSS_SECRET_KEY':'x'})
        with self.assertRaisesRegex(r.Hold,'LOGIN'):
            self.runbook.stage_activation(self.db|{'SPRING_DATASOURCE_URL':r.URL.replace('13316','13306')},
                                          self.db_pins,self.private)
        self.model.files[s.LEDGER]=s.HEADER
        with self.assertRaisesRegex(r.Hold,'PILOT_REQUIRED'):
            self.runbook.stage_activation(self.db,self.db_pins,self.private)
        self.model.files[s.LAUNCH+'/runtime.py']=b'changed'
        with self.assertRaisesRegex(r.Hold,'STAGE_DRIFT'):
            self.runbook.stage_activation(self.db,self.db_pins,self.private)
        self.assertEqual(self.model.running,{s.OPERATOR,s.DB})

    def test_ambiguous(self):
        self.prepare()
        with self.assertRaisesRegex(r.Hold,'OPEN'):
            self.runbook.activate()
        self.assertFalse(self.probes)
        self.assertEqual(self.model.running,{s.OPERATOR,s.DB})
        with self.assertRaises(r.Hold):
            self.runbook.resume_b1(lambda:True)

    def test_unhealthy(self):
        self.prepare()
        self.open=True
        self.mismatch='app'
        with self.assertRaisesRegex(r.Hold,'UNHEALTHY'):
            self.runbook.activate()
        self.assertEqual(self.model.running,{s.OPERATOR,s.DB})
        self.assertEqual(self.probes,['sender','app'])
        with self.assertRaises(r.Hold):
            self.runbook.resume_b1(lambda:True)

    def test_close_exposed_site(self):
        self.prepare()
        self.open=True
        self.mismatch='nginx'
        with self.assertRaisesRegex(r.Hold,'UNHEALTHY'):
            self.runbook.activate()
        self.assertEqual(self.runbook.phase,'quarantined')
        self.assertEqual(self.model.running,{s.OPERATOR,s.DB})
        self.assertEqual(self.model.events[-4:-1],[('stop',unit) for unit in s.ORDER])
        self.assertTrue(all(self.model.files[drop(unit,s.GUARD)]==s.FENCE for unit in s.ORDER))
        with self.assertRaises(r.Hold):
            self.runbook.resume_b1(lambda:True)

    def test_changed_host(self):
        self.model.files[s.SYSTEM+s.APP]=b'changed'
        with self.assertRaisesRegex(r.Hold,'APP_UNIT'):
            self.runbook.stage()
        self.assertEqual(self.model.events,[])


if __name__=='__main__':
    unittest.main(verbosity=2)
